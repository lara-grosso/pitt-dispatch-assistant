"""Drive a shift as a live feed: calls arrive on the clock and the agent decides as they come.

Two sources of decisions, same loop:
    live_decider(client, model)   Claude decides now, through the tools (needs an API key)
    saved_decider(run)            replays the decisions of a saved run (outputs/shift_runs/*.json)
                                  through the same tools, so the shift state is rebuilt exactly

Each wake-up returns the agent's tick: its tool calls, a summary and how long it took.
"""
import pandas as pd

from shift_agent import run_tick
from shift_replay import ShiftReplay, load_stream

ACTING = {"request_backup": "backup", "escalate_overdue": "overdue_backup", "flag_for_review": "review"}


def live_decider(client, model):
    def decide(shift, brief):
        return run_tick(shift, brief, client, model)
    return decide


def saved_decider(run):
    ticks = iter(run["ticks"])

    def decide(shift, brief):
        tick = next(ticks, None)
        if tick is None:
            return {"time": shift.clock.strftime("%H:%M"), "steps": [], "summary": "", "seconds": 0}
        new = [c["call_number"] for c in brief["new_calls"]]
        if "new_calls" in tick and tick["new_calls"] != new:
            raise ValueError("This saved run was recorded with a different replay; rerun evaluate_shift.py --agent.")
        for step in tick["steps"]:
            shift.run_tool(step["tool"], step["input"])
        return tick
    return decide


def waiting_at(shift, t):
    """Calls already seen whose ambulance has not arrived at time t, with minutes waited."""
    calls = load_stream().loc[sorted(shift.seen)]
    open_calls = calls[calls["arrival_time"] > t]
    return [{"call_number": c, "neighborhood": row["neighborhood"],
             "waiting_min": (t - row["time"]).total_seconds() / 60} for c, row in open_calls.iterrows()]


def describe_tick(tick):
    """What the agent decided for each call in one wake-up: score, action, reason."""
    scores, actions = {}, []
    for step in tick["steps"]:
        if step["tool"] == "score_calls":
            for c in step["output"].get("calls", []):
                if "risk_score_percent" in c:
                    scores[c["call_number"]] = c
        elif step["tool"] in ACTING:
            ok = "error" not in step["output"]
            actions.append({"call_number": str(step["input"]["call_number"]), "kind": ACTING[step["tool"]],
                            "reason": step["input"].get("reason", ""), "ok": ok,
                            "error": step["output"].get("error")})
    log = [s["input"]["note"] for s in tick["steps"] if s["tool"] == "write_log"]
    return scores, actions, (log[-1] if log else "")


def run_feed(start, hours, decide):
    """Run a whole shift without a display; returns the shift. Used by the tests."""
    shift = ShiftReplay(pd.Timestamp(start), hours)
    while not shift.finished():
        brief = shift.advance()
        if shift.needs_agent(brief):
            decide(shift, brief)
            shift.approve_all()
    return shift
