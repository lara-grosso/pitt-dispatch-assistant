"""The PITT shift agent: watches a dispatch shift and manages its backup budget.

Each time a new call arrives, or a waiting call reaches 15 minutes without an ambulance (see
shift_replay.py), the agent gets a briefing and decides, with tools, what to look into and do:

    score_calls        PITT risk scores for new calls (several at once)
    call_details       the full record of one call
    get_area_history   late rates for a neighbourhood and hour, 2022-2024
    search_guidance    the reference documents (alert policy, equity floor, ...)
    request_backup     ask the dispatcher to approve early backup (uses the shift budget)
    escalate_overdue   ask for backup on a call already waiting 15+ minutes (outside the budget)
    flag_for_review    put a call on the dispatcher's review list
    write_log          leave a note for the rest of the shift

Unlike the single-call assistant (pitt_agent.py), no fixed rule picks the answer. The agent
weighs each call against the budget left, the time left in the shift and the slow-area floor.
"""
import json
import os

from pitt_agent import DEFAULT_MODEL, make_client
import time

from shift_replay import OVERDUE_MIN, ShiftReplay

MAX_STEPS_PER_TICK = 8
MAX_TOKENS = 1200

SYSTEM_PROMPT = f"""You are the PITT shift agent for the San Francisco Fire Department's EMS dispatch.
You watch one dispatch shift. You are woken each time a new priority 3 medical call arrives
and each time a call still waiting reaches {OVERDUE_MIN} minutes without an ambulance. Each time
you get a briefing: the shift status, the new calls, and the calls still waiting for an ambulance.
Decide on new calls now: a backup is most useful when it is sent early.

PITT (Patients In Time Tool) scores each call for the risk that the first ambulance arrives
more than 10 minutes after the 911 call. A score at or above the alert cut-off is an alert.

Your job for the whole shift:
1. Score every new call with score_calls. Never guess a score.
2. Spend the shift's backup budget where it matters most. A backup request asks the
   dispatcher to send extra help early, such as the nearest fire engine with medical staff.
   - The budget is limited. Usually there are more alerts than backups, so do not simply
     back up every alert as it arrives. Compare the call with the budget left and the calls
     still expected in the shift: early in the shift, keep backups for clear alerts well above
     the cut-off; late in the shift, unused budget is wasted, so use it on the best remaining alerts.
   - Honour the slow-area floor: by the end of the shift, at least the number of backups in
     slow_area_floor should go to calls in slow areas. Watch slow_area_backups_still_owed.
   - Look up area history or call details when a decision is close.
3. Flag for review slow-area calls without an alert, and close calls you chose not to back up.
4. Watch the calls still waiting. A call waiting {OVERDUE_MIN} minutes or more is overdue: use
   escalate_overdue if it has not been escalated yet. This does not use the budget.
5. Before you finish each briefing, write one short log line with write_log: what you did and why,
   with the budget left. Your next briefings show your recent log lines, so use them to plan.

Rules:
- Use only numbers from the briefing and the tools.
- Each request needs a one-sentence reason a dispatcher can check (score, cut-off, area, wait).
- Use search_guidance when you need the policy, for example the first time you use the
  equity floor or the first overdue call.
- PITT predicts risk. It does not show that backup shortens the wait. The dispatcher decides.
- When you have acted on everything in the briefing, reply with a one-line summary and no tool call."""

TOOL_DEFINITIONS = [
    {"name": "score_calls",
     "description": "PITT risk scores for calls that have arrived, up to 30 at once. Returns each score, "
                    "whether it is an alert, and whether the call is in a slow area.",
     "input_schema": {"type": "object", "properties": {
         "call_numbers": {"type": "array", "items": {"type": "string"}}}, "required": ["call_numbers"]}},
    {"name": "call_details",
     "description": "The full record of one call that has arrived.",
     "input_schema": {"type": "object", "properties": {"call_number": {"type": "string"}},
                      "required": ["call_number"]}},
    {"name": "get_area_history",
     "description": "How often ambulances were late in a neighbourhood and hour in 2022-2024, and whether "
                    "it is a slow area.",
     "input_schema": {"type": "object", "properties": {
         "neighborhood": {"type": "string"}, "hour": {"type": "integer"}}, "required": ["neighborhood", "hour"]}},
    {"name": "search_guidance",
     "description": "Search the reference documents: response standard, PITT model card, alert policy, "
                    "equity floor for slow areas, known delay factors.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "request_backup",
     "description": "Ask the dispatcher to approve early backup for a call. Uses one unit of the shift budget.",
     "input_schema": {"type": "object", "properties": {
         "call_number": {"type": "string"}, "reason": {"type": "string"}}, "required": ["call_number", "reason"]}},
    {"name": "escalate_overdue",
     "description": f"Ask for backup on a call that has waited {OVERDUE_MIN}+ minutes with no ambulance. "
                    "Does not use the budget.",
     "input_schema": {"type": "object", "properties": {
         "call_number": {"type": "string"}, "reason": {"type": "string"}}, "required": ["call_number", "reason"]}},
    {"name": "flag_for_review",
     "description": "Put a call on the dispatcher's review list, for example a slow-area call without an alert.",
     "input_schema": {"type": "object", "properties": {
         "call_number": {"type": "string"}, "reason": {"type": "string"}}, "required": ["call_number", "reason"]}},
    {"name": "write_log",
     "description": "Write one line in the shift log. Your next briefings show your recent lines.",
     "input_schema": {"type": "object", "properties": {"note": {"type": "string"}}, "required": ["note"]}},
]


def briefing_message(shift, brief):
    recent = shift.log[-4:]
    already = sorted({a.call_number for a in shift.actions})
    return ("Briefing\n" + json.dumps(brief, indent=1)
            + "\n\nYour recent log lines:\n" + (json.dumps(recent, indent=1) if recent else "(none yet)")
            + "\n\nCalls you have already acted on: " + (", ".join(already) if already else "none"))


def run_tick(shift, brief, client, model, on_event=None):
    """One briefing: let the model use tools until it has acted on everything."""
    began = time.monotonic()
    messages = [{"role": "user", "content": briefing_message(shift, brief)}]
    steps = []
    summary = ""
    for _ in range(MAX_STEPS_PER_TICK):
        response = client.messages.create(model=model, max_tokens=MAX_TOKENS, system=SYSTEM_PROMPT,
                                          tools=TOOL_DEFINITIONS, messages=messages)
        requests = [b for b in response.content if b.type == "tool_use"]
        if not requests:
            summary = "\n".join(b.text for b in response.content if b.type == "text").strip()
            break
        messages.append({"role": "assistant", "content": response.content})
        results = []
        for request in requests:
            output = shift.run_tool(request.name, dict(request.input))
            step = {"time": shift.clock.strftime("%H:%M"), "tool": request.name,
                    "input": dict(request.input), "output": output}
            steps.append(step)
            if on_event:
                on_event(step)
            results.append({"type": "tool_result", "tool_use_id": request.id, "content": json.dumps(output)})
        messages.append({"role": "user", "content": results})
    return {"time": shift.clock.strftime("%H:%M"), "steps": steps, "summary": summary,
            "new_calls": [c["call_number"] for c in brief["new_calls"]],
            "seconds": round(time.monotonic() - began, 1)}


def run_shift(start, hours=4, client=None, model=None, approve=None, on_event=None, verbose=False):
    """Replay a whole shift. approve(shift) decides pending requests; by default all are approved."""
    client = client or make_client()
    model = model or os.environ.get("PITT_LLM_MODEL", DEFAULT_MODEL)
    shift = ShiftReplay(start, hours)
    ticks = []
    while not shift.finished():
        brief = shift.advance()
        if not shift.needs_agent(brief):
            continue   # nothing new: no need to wake the model
        tick = run_tick(shift, brief, client, model, on_event)
        ticks.append(tick)
        if verbose:
            acts = [s for s in tick["steps"] if s["tool"] in ("request_backup", "escalate_overdue", "flag_for_review")]
            print(f"{tick['time']}  {len(brief['new_calls'])} new  " +
                  "  ".join(f"{s['tool']}({s['input'].get('call_number')})" for s in acts))
        (approve or ShiftReplay.approve_all)(shift)
    return shift, ticks


if __name__ == "__main__":
    import sys
    start = sys.argv[1] if len(sys.argv) > 1 else "2026-02-13 16:00"
    shift, _ = run_shift(start, verbose=True)
    print(json.dumps(shift.report(), indent=1))
