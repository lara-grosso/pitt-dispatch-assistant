"""The agent's side of the CAD feed: read events as cad_simulator.py pushes them, and decide.

FeedShift keeps the same tools and briefing as the replay (shift_replay.ShiftReplay), but it
knows only what the feed has told it: calls that have been received, the clock, and which
calls an ambulance has reached. It scores each call with the PITT model when it arrives.

    python cad_feed.py            # follow the feed in this terminal, with the rule stand-in
    python cad_feed.py --claude   # follow it with Claude deciding (needs an API key)
"""
import argparse
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from cad_simulator import FEED
from pitt_tools import CATEGORIES, INPUTS, _model
from shift_replay import OVERDUE_MIN, ShiftReplay, paced_choice

COLUMNS = ["time", "arrival_time", "risk_score", "actual_wait_min", "actual_late", "neighborhood",
           "original_priority", "ambulances_busy", "calls_last_hour", "km_to_nearest_station",
           "day_of_week", "is_raining", "is_holiday", "call_number"]


def score_card(card):
    row = pd.DataFrame([{c: card[c] for c in INPUTS}])
    for c in CATEGORIES:
        row[c] = row[c].astype(str)
    return float(_model().predict_proba(row)[:, 1][0])


class FeedReader:
    """Reads new lines of the feed file. Starts afresh when the simulator starts a new shift."""

    def __init__(self, path=FEED, skip_finished=False):
        self.path, self.offset, self.inode = Path(path), 0, None
        if skip_finished and self.path.exists() and '"shift_end"' in self.path.read_text():
            # the file holds a shift that is already over: wait for the next one
            self.inode, self.offset = self.path.stat().st_ino, self.path.stat().st_size

    def read(self):
        if not self.path.exists():
            return []
        stat = self.path.stat()
        if stat.st_ino != self.inode or stat.st_size < self.offset:
            self.inode, self.offset = stat.st_ino, 0
        with open(self.path) as f:
            f.seek(self.offset)
            chunk = f.read()
        lines = chunk.split("\n")
        complete, rest = lines[:-1], lines[-1]
        self.offset += len(chunk) - len(rest)
        return [json.loads(line) for line in complete if line.strip()]


@dataclass
class FeedShift(ShiftReplay):
    rows: dict = field(default_factory=dict)
    ended: bool = False
    marked: set = field(default_factory=set)   # overdue calls the agent has already been woken for
    source: str = ""

    def _calls(self):
        frame = pd.DataFrame(list(self.rows.values()), columns=COLUMNS)
        return frame.set_index("call_number", drop=False) if len(frame) else frame

    def arrived_by_now(self):
        return self._calls()

    def finished(self):
        return self.ended

    def waiting(self):
        out = []
        for c, r in self.rows.items():
            if pd.isna(r["arrival_time"]) or r["arrival_time"] > self.clock:
                minutes = (self.clock - r["time"]).total_seconds() / 60
                out.append({"call_number": c, "neighborhood": r["neighborhood"],
                            "waiting_min": round(minutes, 1), "overdue": minutes >= OVERDUE_MIN})
        return out

    def ingest(self, event):
        t = pd.Timestamp(event["sim_time"][:19])
        self.clock = max(self.clock, t)
        kind = event["type"]
        if kind == "call_received":
            card = event["call"]
            self.rows[card["call_number"]] = {
                **{c: card.get(c) for c in COLUMNS}, "time": pd.Timestamp(str(card["received"])[:19]),
                "arrival_time": pd.NaT, "risk_score": score_card(card),
                "actual_wait_min": float("nan"), "actual_late": float("nan")}
        elif kind == "unit_on_scene" and event["call_number"] in self.rows:
            r = self.rows[event["call_number"]]
            r["arrival_time"] = t
            r["actual_wait_min"] = (t - r["time"]).total_seconds() / 60
            r["actual_late"] = int(r["actual_wait_min"] > 10)
        elif kind == "shift_end":
            self.ended = True

    def take_briefing(self):
        """Briefing with the calls received since the last one."""
        new = [c for c in self.rows if c not in self.seen]
        self.seen.update(new)
        return self.briefing(self._calls().loc[new] if new else pd.DataFrame(columns=COLUMNS))

    def needs_agent(self, brief):
        """New calls, or a call that has just reached the overdue mark (once per call)."""
        escalated = {a.call_number for a in self.actions if a.kind == "overdue_backup"}
        fresh = [w["call_number"] for w in brief["still_waiting"]
                 if w["overdue"] and w["call_number"] not in escalated | self.marked]
        self.marked.update(fresh)
        return bool(brief["new_calls"]) or bool(fresh)


def start_shift(event):
    shift = FeedShift(pd.Timestamp(event["start"]), event["hours"])
    shift.source = f"{event['source']} at {event['speed']:g}x"
    return shift


def rule_decider():
    """No language model: the agent's written-down rule (paced_choice), through the same tools."""
    def decide(shift, brief):
        steps = []

        def use(tool, inp):
            out = shift.run_tool(tool, inp)
            steps.append({"tool": tool, "input": inp, "output": out})
            return out

        began = time.monotonic()
        new = [c["call_number"] for c in brief["new_calls"]]
        if new:
            for s in use("score_calls", {"call_numbers": new})["calls"]:
                if "risk_score_percent" not in s:
                    continue
                choice = paced_choice(shift, s["call_number"], s["risk_score_percent"] / 100, s["slow_area"])
                if choice == "backup":
                    use("request_backup", {"call_number": s["call_number"],
                                           "reason": f"Risk {s['risk_score_percent']}% is a clear alert and the budget allows it."})
                elif choice == "review":
                    use("flag_for_review", {"call_number": s["call_number"],
                                            "reason": f"Risk {s['risk_score_percent']}%: "
                                                      + ("slow area." if s["slow_area"] else "marginal alert, budget held.")})
        escalated = {a.call_number for a in shift.actions if a.kind == "overdue_backup"}
        for w in brief["still_waiting"]:
            if w["overdue"] and w["call_number"] not in escalated:
                use("escalate_overdue", {"call_number": w["call_number"],
                                         "reason": f"Waiting {w['waiting_min']} minutes with no ambulance."})
        st = shift.status()
        use("write_log", {"note": f"{len(new)} new call(s); backups left {st['backups_left']}, "
                                  f"slow-area owed {st['slow_area_backups_still_owed']}."})
        return {"time": shift.clock.strftime("%H:%M"), "steps": steps, "summary": "rule",
                "new_calls": new, "seconds": round(time.monotonic() - began, 1)}
    return decide


def follow(decide, reader=None, poll=0.25, on_event=None, on_decision=None, stop=None):
    """Follow the feed until the shift ends. Returns the shift."""
    reader = reader or FeedReader()
    shift = None
    while True:
        for event in reader.read():
            if event["type"] == "shift_start":
                shift = start_shift(event)
            if shift is None:
                continue
            shift.ingest(event)
            if on_event:
                on_event(shift, event)
        if shift is not None:
            brief = shift.take_briefing()
            if shift.needs_agent(brief) and not shift.finished():
                tick = decide(shift, brief)
                shift.approve_all()   # a stand-in dispatcher approves every request
                if on_decision:
                    on_decision(shift, brief, tick)
            if shift.finished():
                return shift
        if stop and stop():
            return shift
        time.sleep(poll)


def main():
    p = argparse.ArgumentParser(description="Follow the CAD feed and decide as calls arrive.")
    p.add_argument("--claude", action="store_true", help="Claude decides (needs an API key)")
    a = p.parse_args()
    if a.claude:
        from live_feed import live_decider
        from pitt_agent import DEFAULT_MODEL, make_client
        decide = live_decider(make_client(), DEFAULT_MODEL)
    else:
        decide = rule_decider()

    def on_decision(shift, brief, tick):
        acts = [f"{s['tool']}({s['input'].get('call_number')})" for s in tick["steps"]
                if s["tool"] in ("request_backup", "escalate_overdue", "flag_for_review") and "error" not in s["output"]]
        print(f"{shift.clock:%H:%M:%S}  agent: {len(brief['new_calls'])} new, {' '.join(acts) or 'no action'}", flush=True)

    print(f"Following {FEED} ...", flush=True)
    shift = follow(decide, on_decision=on_decision)
    print(json.dumps(shift.report(), indent=1, default=str))


if __name__ == "__main__":
    main()
