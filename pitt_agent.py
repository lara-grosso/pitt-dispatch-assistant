"""The PITT dispatch assistant.

One call comes in. The assistant asks the language model what to do. The model can call
three tools (see pitt_tools.py), and when it has what it needs it writes a short
recommendation for the dispatcher.

The API key is read from the ANTHROPIC_API_KEY setting (a .env file next to this file).
"""
import json
import os
import re
from pathlib import Path

from pitt_tools import TOOL_DEFINITIONS, call_facts, run_tool

DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_STEPS = 6          # at most this many round trips to the model per call
MAX_TOKENS = 700

SYSTEM_PROMPT = """You are the PITT dispatch assistant for the San Francisco Fire Department.
PITT (Patients In Time Tool) scores each priority 3 emergency medical call for the risk that
the first ambulance arrives more than 10 minutes after the 911 call. You help the dispatcher
decide whether to send backup early.

For every call, use all three tools:
1. Call get_risk_score first. Never estimate a risk score yourself.
2. Call get_area_history for the call's neighbourhood and hour.
3. Call search_guidance once to find the policy that applies: the alert policy when there is
   an alert, the equity floor when a slow-area call has no alert, and the policy for calls
   without an alert otherwise.

Decide with these rules, in this order:
- If the alert is true, recommend BACKUP.
- If the alert is false and the neighbourhood is a slow area, recommend REVIEW.
- Otherwise recommend STANDARD.

Then answer in exactly this format:

RECOMMENDATION: <BACKUP, REVIEW or STANDARD>
RISK: <risk score>% (alert cut-off <cut-off>%)
WHY:
- <reason based on the tool results>
- <reason based on the tool results>
POLICY: <title of the reference document you used>: <what it says to do, in one sentence>
NOTE: <one sentence on a limit or caveat that matters for this call>

Rules for the answer:
- Use only numbers that appear in the tool results or the call record. Do not invent figures.
- Give exactly two reasons, each one sentence.
- Keep the whole answer under 120 words.
- Write for a dispatcher: plain words, no jargon.
- Every call PITT scores has a final priority of 3. The initial priority is the call-taker's
  first rating. Read initial_priority_note, and never treat the initial priority as a reason
  to doubt the score.
- Do not present a fact from the call record as a risk factor unless a tool result or a
  reference document supports it.
- If get_area_history returns a small_sample_warning, do not use that neighbourhood's rates as a reason.
- PITT predicts risk. It does not show that backup shortens the wait. The dispatcher decides."""


def load_key():
    """Read ANTHROPIC_API_KEY from a .env file next to this file, if present."""
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, _, value = line.partition("=")
                os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def make_client():
    """Create the connection to the language model."""
    import anthropic
    if not load_key():
        raise RuntimeError("No API key found. Copy .env.example to .env and paste your key after the = sign.")
    return anthropic.Anthropic()


def expected_recommendation(alert, slow_area):
    """The decision rule the assistant is told to follow. Used to check its answers."""
    if alert:
        return "BACKUP"
    return "REVIEW" if slow_area else "STANDARD"


def parse_recommendation(text):
    match = re.search(r"RECOMMENDATION:\s*\**\s*(BACKUP|REVIEW|STANDARD)", text or "", flags=re.IGNORECASE)
    return match.group(1).upper() if match else None


def parse_policy(text):
    """The reference document the answer says it used."""
    match = re.search(r"POLICY:\s*\**\s*(.+)", text or "", flags=re.IGNORECASE)
    return match.group(1).strip() if match else None


def run_assistant(call_number, client=None, model=None, verbose=False):
    """Handle one call. Returns the answer and a record of every tool call."""
    client = client or make_client()
    model = model or os.environ.get("PITT_LLM_MODEL", DEFAULT_MODEL)
    facts = call_facts(call_number)
    messages = [{
        "role": "user",
        "content": "A new emergency medical call has arrived. Call record:\n"
                   + json.dumps(facts, indent=1)
                   + "\n\nWhat should the dispatcher do?",
    }]
    trace = []
    answer = ""
    finished = False

    for _ in range(MAX_STEPS):
        response = client.messages.create(model=model, max_tokens=MAX_TOKENS, system=SYSTEM_PROMPT,
                                          tools=TOOL_DEFINITIONS, messages=messages)
        tool_requests = [block for block in response.content if block.type == "tool_use"]
        if not tool_requests:
            answer = "\n".join(block.text for block in response.content if block.type == "text").strip()
            finished = True
            break

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for request in tool_requests:
            output = run_tool(request.name, dict(request.input))
            trace.append({"tool": request.name, "input": dict(request.input), "output": output})
            if verbose:
                print(f"  tool: {request.name}({json.dumps(dict(request.input))})")
            results.append({"type": "tool_result", "tool_use_id": request.id, "content": json.dumps(output)})
        messages.append({"role": "user", "content": results})

    return {
        "call_number": str(call_number),
        "facts": facts,
        "answer": answer,
        "recommendation": parse_recommendation(answer),
        "trace": trace,
        "finished": finished,
        "model": model,
    }
