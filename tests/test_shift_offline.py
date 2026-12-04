"""Checks for the shift replay and the shift agent that run without an API key.

    python tests/test_shift_offline.py

A stand-in for the language model follows the paced budget rule in shift_replay.py through
the agent's tools. It proves the replay, the tools and the agent loop work end to end.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import shift_agent
import shift_replay as sr

START = "2026-02-13 16:00"


class StandInShiftModel:
    """Imitates the model through the tools: score, act, log, then a one-line summary."""

    def __init__(self, shift_ref):
        self.shift_ref = shift_ref
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, model, max_tokens, system, tools, messages):
        shift = self.shift_ref[0]
        brief = json.loads(messages[0]["content"].split("Briefing\n")[1].split("\n\nYour recent")[0])
        done = [b for m in messages[1:] if m["role"] == "user" for b in m["content"]]
        if not done:
            new = [c["call_number"] for c in brief["new_calls"]]
            return self._tools([("score_calls", {"call_numbers": new})] if new else [])
        if len(done) == 1 and brief["new_calls"]:
            scores = json.loads(done[0]["content"])["calls"]
            uses = []
            for s in scores:
                choice = sr.paced_choice(shift, s["call_number"], s["risk_score_percent"] / 100, s["slow_area"])
                if choice == "backup":
                    uses.append(("request_backup", {"call_number": s["call_number"],
                                                    "reason": f"Risk {s['risk_score_percent']}% is an alert."}))
                elif choice == "review":
                    uses.append(("flag_for_review", {"call_number": s["call_number"], "reason": "Slow area or close call."}))
            for w in brief["still_waiting"]:
                if w["overdue"]:
                    uses.append(("escalate_overdue", {"call_number": w["call_number"],
                                                      "reason": f"Waiting {w['waiting_min']} minutes."}))
            uses.append(("write_log", {"note": f"{len(scores)} new calls; backups left {brief['status']['backups_left']}."}))
            return self._tools(uses)
        if not brief["new_calls"] and len(done) == 0:
            return self._tools([])
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="Done.")], stop_reason="end_turn")

    def _tools(self, uses):
        if not uses:
            # only overdue calls in this briefing
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Nothing to do.")], stop_reason="end_turn")
        blocks = [SimpleNamespace(type="tool_use", id=f"toolu_{i}", name=n, input=a) for i, (n, a) in enumerate(uses)]
        return SimpleNamespace(content=blocks, stop_reason="tool_use")


def main():
    # The replay never shows the outcome before it happens
    shift = sr.ShiftReplay(START)
    brief = shift.advance()
    text = json.dumps(brief)
    for hidden in ["actual_late", "actual_wait_min", "risk_score\"", "arrival_time"]:
        assert hidden not in text, f"{hidden} must not reach the agent"
    assert "error" in shift.tool_score_calls(["999999999"])["calls"][0], "future calls must be hidden"
    future = sr.load_stream()
    future = future[future["time"] > shift.clock + sr.pd.Timedelta(hours=1)].index[0]
    assert "error" in shift.tool_request_backup(future, "x"), "cannot act on a call that has not arrived"
    print("Replay hides the future: OK")

    # Event-driven: each call reaches the agent at the moment it arrives, never later
    shift = sr.ShiftReplay(START)
    while not shift.finished():
        brief = shift.advance()
        for c in brief["new_calls"]:
            arrived = sr.load_stream().loc[c["call_number"], "time"]
            assert arrived == shift.clock, f"call {c['call_number']} shown {shift.clock - arrived} late"
    assert len(shift.seen) == len(shift._calls())
    print(f"Every call shown the moment it arrives: OK ({len(shift.seen)} calls)")

    # Budget is enforced by the tool, not by the prompt
    shift = sr.ShiftReplay(START)
    while not shift.finished():
        brief = shift.advance()
        for c in brief["new_calls"]:
            shift.tool_request_backup(c["call_number"], "test")
    assert len([a for a in shift.actions if a.kind == "backup"]) == shift.budget
    print(f"Budget enforced: OK ({shift.budget} backups)")

    # Full shift through the agent loop with the stand-in model
    ref = [None]
    original = sr.ShiftReplay.__post_init__

    def remember(self):
        original(self)
        ref[0] = self
    sr.ShiftReplay.__post_init__ = remember
    try:
        shift, ticks = shift_agent.run_shift(START, client=StandInShiftModel(ref), model="stand-in")
    finally:
        sr.ShiftReplay.__post_init__ = original
    report = shift.report()
    assert report["backups_sent"] <= report["backup_budget"]
    assert report["slow_area_backups"] >= min(shift.floor, report["backups_sent"])
    assert shift.log, "the agent should have written log lines"
    print(f"Agent loop over a 4-hour shift: OK ({len(ticks)} briefings, "
          f"{sum(len(t['steps']) for t in ticks)} tool calls)")
    print(json.dumps(report, indent=1))

    # The live feed replays a saved run through the same tools and ends in the same state
    import live_feed
    saved = sr.HERE / "outputs" / "shift_runs" / "2026-02-13_1600.json"
    if saved.exists():
        run = json.loads(saved.read_text())
        if all("new_calls" in t for t in run["ticks"]):
            replayed = live_feed.run_feed(run["start"], run["hours"], live_feed.saved_decider(run))
            assert replayed.report() == run["report"], "saved run must replay to the same report"
            print("Saved run replays exactly in the live feed: OK")

    # The CAD feed: a simulator thread pushes a real hour of calls; the agent side follows the feed
    import tempfile
    import threading
    import time as _time
    import cad_feed
    import cad_simulator
    feed = Path(tempfile.mkdtemp()) / "cad_feed.jsonl"
    sim = threading.Thread(target=cad_simulator.run, args=("replay", START, 1, 240),
                           kwargs=dict(feed=feed, quiet=True), daemon=True)
    sim.start()
    _time.sleep(0.2)
    ref2 = [None]
    decide = cad_feed.rule_decider()
    shift = cad_feed.follow(lambda s, b: (ref2.__setitem__(0, s), decide(s, b))[1],
                            reader=cad_feed.FeedReader(feed), poll=0.05)
    sim.join(5)
    expected = sr.ShiftReplay(START, 1)._calls()
    assert set(shift.rows) == set(expected.index), "every call pushed must reach the agent"
    assert shift.report()["overdue_escalations"] >= 1, "the overdue call at 16:36 must be escalated"
    print(f"CAD feed, simulator to agent: OK ({len(shift.rows)} calls, "
          f"{shift.report()['overdue_escalations']} escalated)")
    generated = cad_simulator.generate_calls(sr.pd.Timestamp(START), sr.pd.Timestamp(START) + sr.pd.Timedelta(hours=4), seed=1)
    assert generated and all(c["call_number"].startswith("SIM") for _, c, _ in generated)
    assert all("actual_wait_min" not in c and "risk_score" not in c for _, c, _ in generated), "no outcome in a call"
    print(f"Generated calls: OK ({len(generated)} in 4 hours, no outcomes on the dispatcher's screen)")
    print("\nAll shift checks passed.")


if __name__ == "__main__":
    main()
