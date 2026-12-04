"""Replay a real dispatch shift, call by call, on a clock.

The replay feeds real 2026 calls (assets/shift_calls.csv.gz) to the agent in the order they
arrived. The agent is woken by events, as a dispatcher would be: each time a new call
arrives, and each time a call still waiting reaches 15 minutes without an ambulance. Each
time it gets a briefing: the new calls, the calls still waiting for an ambulance, and the
state of the shift's backup budget. It then uses the tools below to look into calls and act.

What the agent can and cannot see is the same as a dispatcher at that moment:
- it sees each call's record when the call arrives, never the outcome;
- it learns that an ambulance arrived only once the replay clock passes the arrival time;
- it sees that a call is still waiting, and for how long.

Backup requests go to a dispatcher for approval. In the web app a person approves them; in
the evaluation a stand-in dispatcher approves every request.

The agent's decisions do not change what happened. The replay shows which calls the agent
would have flagged and when, not how long the patients would have waited with backup.
"""
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import pandas as pd

from pitt_tools import DAYS, _priority_note, _reference, get_area_history, search_guidance

HERE = Path(__file__).parent
OVERDUE_MIN = 15         # a call with no ambulance after this long is overdue
BUDGET_SHARE = 0.20      # backup budget: 20% of the calls expected in the shift (Project 1)
FLOOR_SHARE = 0.25       # share of the budget kept for slow-area calls (equity floor)


@lru_cache(maxsize=1)
def load_stream():
    calls = pd.read_csv(HERE / "assets" / "shift_calls.csv.gz",
                        dtype={"call_number": str, "original_priority": str, "zipcode": str,
                               "station_area": str, "supervisor_district": str})
    calls["time"] = pd.to_datetime(calls["received"].str[:19])
    calls["arrival_time"] = calls["time"] + pd.to_timedelta(calls["actual_wait_min"], unit="min")
    return calls.set_index("call_number", drop=False)


@lru_cache(maxsize=1)
def slow_areas():
    table = pd.read_csv(HERE / "assets" / "area_history.csv")
    return set(table.loc[table["slow_area"] == 1, "neighborhood"])


@lru_cache(maxsize=1)
def calls_per_hour():
    """Average calls in each hour of the day over the whole stream, for budget planning."""
    calls = load_stream()
    days = calls["time"].dt.date.nunique()
    return (calls.groupby(calls["time"].dt.hour).size() / days).to_dict()


def expected_calls(start, end):
    """Calls expected between two times, from the average for each hour of the day."""
    per_hour = calls_per_hour()
    total, t = 0.0, pd.Timestamp(start)
    while t < end:
        step = min(t.floor("h") + pd.Timedelta(hours=1), end)
        total += per_hour.get(t.hour, 0) * (step - t).total_seconds() / 3600
        t = step
    return total


@dataclass
class Action:
    time: pd.Timestamp
    call_number: str
    kind: str            # backup, review, overdue_backup
    reason: str
    status: str = "pending"   # pending, approved, rejected


@dataclass
class ShiftReplay:
    start: pd.Timestamp
    hours: int = 4
    clock: pd.Timestamp = None
    budget: int = 0
    floor: int = 0
    actions: list = field(default_factory=list)
    log: list = field(default_factory=list)
    seen: set = field(default_factory=set)
    scored: dict = field(default_factory=dict)

    def __post_init__(self):
        self.start = pd.Timestamp(self.start)
        self.clock = self.clock or self.start
        self.end = self.start + pd.Timedelta(hours=self.hours)
        expected = expected_calls(self.start, self.end)
        self.budget = max(1, round(BUDGET_SHARE * expected))
        self.floor = max(1, round(FLOOR_SHARE * self.budget))

    # ---------- what happened, on the clock ----------

    def _calls(self):
        calls = load_stream()
        return calls[(calls["time"] >= self.start) & (calls["time"] < self.end)]

    def arrived_by_now(self):
        calls = self._calls()
        return calls[calls["time"] <= self.clock]

    def needs_agent(self, brief):
        """Wake the model only for new calls or an overdue call not yet escalated."""
        escalated = {a.call_number for a in self.actions if a.kind == "overdue_backup"}
        return bool(brief["new_calls"]) or any(w["overdue"] and w["call_number"] not in escalated
                                               for w in brief["still_waiting"])

    def finished(self):
        return self.clock >= self.end

    def next_event(self):
        """When the agent should next be woken: the next call to arrive, or the next moment a
        call already seen reaches the overdue mark. The shift end if neither comes first."""
        calls = self._calls()
        times = [self.end]
        upcoming = calls[~calls.index.isin(self.seen) & (calls["time"] >= self.clock)]
        if len(upcoming):
            times.append(upcoming["time"].min())
        escalated = {a.call_number for a in self.actions if a.kind == "overdue_backup"}
        marks = calls.loc[calls.index.isin(self.seen) & ~calls.index.isin(escalated), "time"] \
            + pd.Timedelta(minutes=OVERDUE_MIN)
        marks = marks[marks > self.clock]
        if len(marks):
            times.append(marks.min())
        return min(times)

    def advance(self):
        """Move the clock to the next event and return the briefing for the agent."""
        self.clock = min(self.next_event(), self.end)
        calls = self.arrived_by_now()
        new = calls[~calls.index.isin(self.seen)]
        if self.clock >= self.end:      # the shift is over: calls at the end time belong to the next
            new = new[new["time"] < self.end]
        self.seen.update(new.index)
        return self.briefing(new)

    # ---------- briefing ----------

    def call_card(self, row):
        """What the dispatcher's screen shows for a call. The outcome is never included."""
        return {
            "call_number": row["call_number"],
            "received": row["time"].strftime("%H:%M"),
            "neighborhood": row["neighborhood"],
            "initial_priority": row["original_priority"],
            "initial_priority_note": _priority_note(row["original_priority"]),
            "ambulances_busy": int(row["ambulances_busy"]),
            "calls_in_last_hour": int(row["calls_last_hour"]),
            "km_to_nearest_station": round(float(row["km_to_nearest_station"]), 2),
        }

    def waiting(self):
        """Calls seen so far whose ambulance has not arrived on the replay clock."""
        calls = self.arrived_by_now()
        open_calls = calls[calls["arrival_time"] > self.clock]
        out = []
        for _, row in open_calls.iterrows():
            minutes = (self.clock - row["time"]).total_seconds() / 60
            out.append({"call_number": row["call_number"], "neighborhood": row["neighborhood"],
                        "waiting_min": round(minutes, 1), "overdue": minutes >= OVERDUE_MIN})
        return out

    def status(self):
        used = [a for a in self.actions if a.kind == "backup" and a.status != "rejected"]
        slow_used = sum(1 for a in used if self._calls().loc[a.call_number, "neighborhood"] in slow_areas())
        minutes_left = (self.end - self.clock).total_seconds() / 60
        return {
            "clock": self.clock.strftime("%a %d %b %H:%M"),
            "shift_ends": self.end.strftime("%H:%M"),
            "hours_left": round(minutes_left / 60, 2),
            "backup_budget": self.budget,
            "backups_used": len(used),
            "backups_left": self.budget - len(used),
            "slow_area_floor": self.floor,
            "slow_area_backups_used": slow_used,
            "slow_area_backups_still_owed": max(0, self.floor - slow_used),
            "expected_calls_rest_of_shift": round(expected_calls(self.clock, self.end), 1),
            "calls_so_far": len(self.seen),
            "reviews_flagged": sum(1 for a in self.actions if a.kind == "review"),
            "overdue_escalations": sum(1 for a in self.actions if a.kind == "overdue_backup"),
        }

    def briefing(self, new):
        return {
            "status": self.status(),
            "new_calls": [self.call_card(row) for _, row in new.iterrows()],
            "still_waiting": self.waiting(),
            "decisions_waiting_for_dispatcher": [a.call_number for a in self.actions if a.status == "pending"],
        }

    # ---------- tools the agent can use ----------

    def tool_score_calls(self, call_numbers):
        """PITT risk scores for calls that have arrived. Several calls at once."""
        ref = _reference()
        calls = self.arrived_by_now()
        out = []
        for call in [str(c) for c in call_numbers][:30]:
            if call not in calls.index:
                out.append({"call_number": call, "error": "No such call has arrived yet."})
                continue
            score = float(calls.loc[call, "risk_score"])
            self.scored[call] = score
            out.append({"call_number": call, "risk_score_percent": round(score * 100, 1),
                        "alert": bool(score >= ref["alert_cutoff"]),
                        "slow_area": calls.loc[call, "neighborhood"] in slow_areas()})
        return {"alert_cutoff_percent": round(ref["alert_cutoff"] * 100, 1), "calls": out}

    def tool_call_details(self, call_number):
        calls = self.arrived_by_now()
        call_number = str(call_number)
        if call_number not in calls.index:
            return {"error": "No such call has arrived yet."}
        row = calls.loc[call_number]
        card = self.call_card(row)
        card.update({"day_of_week": DAYS[int(row["day_of_week"])], "is_raining": bool(row["is_raining"]),
                     "is_holiday": bool(row["is_holiday"])})
        return card

    def _act(self, call_number, kind, reason):
        call_number = str(call_number)
        if call_number not in self.arrived_by_now().index:
            return {"error": "No such call has arrived yet."}
        if any(a.call_number == call_number and a.kind == kind for a in self.actions):
            return {"error": f"A {kind} action already exists for call {call_number}."}
        if kind == "backup" and self.status()["backups_left"] <= 0:
            return {"error": "The backup budget for this shift is used up. Flag the call for review instead."}
        if kind == "overdue_backup" and not any(w["call_number"] == call_number and w["overdue"]
                                                for w in self.waiting()):
            return {"error": f"Call {call_number} is not overdue: an overdue call has waited {OVERDUE_MIN}+ minutes."}
        action = Action(self.clock, call_number, kind, str(reason)[:300],
                        status="approved" if kind == "review" else "pending")
        self.actions.append(action)
        return {"ok": True, "call_number": call_number, "action": kind, "status": action.status,
                "backups_left": self.status()["backups_left"]}

    def tool_request_backup(self, call_number, reason):
        return self._act(call_number, "backup", reason)

    def tool_escalate_overdue(self, call_number, reason):
        return self._act(call_number, "overdue_backup", reason)

    def tool_flag_for_review(self, call_number, reason):
        return self._act(call_number, "review", reason)

    def tool_write_log(self, note):
        self.log.append({"time": self.clock.strftime("%H:%M"), "note": str(note)[:400]})
        return {"ok": True}

    def decide(self, call_number, approve):
        """The dispatcher approves or rejects a pending request."""
        for a in self.actions:
            if a.call_number == str(call_number) and a.status == "pending":
                a.status = "approved" if approve else "rejected"

    def approve_all(self):
        for a in self.actions:
            if a.status == "pending":
                a.status = "approved"

    def run_tool(self, name, arguments):
        tools = {
            "score_calls": self.tool_score_calls,
            "call_details": self.tool_call_details,
            "get_area_history": lambda neighborhood, hour: get_area_history(neighborhood, hour),
            "search_guidance": lambda query: search_guidance(query),
            "request_backup": self.tool_request_backup,
            "escalate_overdue": self.tool_escalate_overdue,
            "flag_for_review": self.tool_flag_for_review,
            "write_log": self.tool_write_log,
        }
        if name not in tools:
            return {"error": f"Unknown tool '{name}'."}
        try:
            return tools[name](**arguments)
        except TypeError as exc:
            return {"error": f"Wrong arguments for {name}: {exc}"}

    # ---------- after the shift: what actually happened ----------

    def report(self):
        """Compare the agent's actions with what happened. Only used after the shift."""
        calls = self._calls()
        late = calls[calls["actual_late"] == 1]
        by_kind = {k: [a for a in self.actions if a.kind == k and a.status == "approved"]
                   for k in ["backup", "review", "overdue_backup"]}
        backups = [a.call_number for a in by_kind["backup"]]
        flagged = set(backups) | {a.call_number for a in by_kind["review"]}
        cutoff = _reference()["alert_cutoff"]
        return {
            "calls": len(calls),
            "late_calls": len(late),
            "backup_budget": self.budget,
            "backups_sent": len(backups),
            "backups_on_late_calls": int(calls.loc[backups, "actual_late"].sum()) if backups else 0,
            "slow_area_backups": sum(calls.loc[c, "neighborhood"] in slow_areas() for c in backups),
            "reviews": len(by_kind["review"]),
            "late_calls_flagged": int(calls.loc[list(flagged), "actual_late"].sum()) if flagged else 0,
            "overdue_escalations": len(by_kind["overdue_backup"]),
            "escalated_calls_that_waited_20_plus_min": int(
                (calls.loc[[a.call_number for a in by_kind["overdue_backup"]], "actual_wait_min"] >= 20).sum()),
            "pitt_alerts_in_shift": int((calls["risk_score"] >= cutoff).sum()),
        }


def paced_choice(shift, call, score, slow):
    """A written-down version of the budget reasoning the agent is asked to do.

    Back up an alert when the budget left covers the alerts still expected, or when the
    score is high, or when the slow-area floor still owes backups. Otherwise review it.
    """
    status = shift.status()
    cutoff = _reference()["alert_cutoff"]
    if score < cutoff:
        return "review" if slow else None
    if status["backups_left"] <= 0:
        return "review"
    alerts_expected = BUDGET_SHARE * status["expected_calls_rest_of_shift"]
    owed = status["slow_area_backups_still_owed"]
    if slow and owed > 0:
        return "backup"
    spare = status["backups_left"] - owed       # backups not reserved for the floor
    if spare <= 0:
        return "review"
    return "backup" if score >= pacing_bar(spare, alerts_expected) else "review"


def pacing_bar(backups_left, alerts_expected):
    """The score an alert needs, so the budget lasts to the end of the shift.

    If the backups left cover the alerts still expected, any alert qualifies. Otherwise
    the bar rises so that about backups_left of the expected alerts would clear it. The
    spread of alert scores comes from 2025 calls (score_reference.json).
    """
    ref = _reference()
    if alerts_expected <= backups_left:
        return ref["alert_cutoff"]
    share = backups_left / alerts_expected                     # share of alerts we can back up
    percentile = 100 - round(100 * BUDGET_SHARE * share)        # alerts are the top 20% of calls
    return max(ref["alert_cutoff"], ref["validation_score_percentiles"][min(100, max(0, percentile))])


def baseline(start, hours=4, policy="pitt_budget"):
    """Simple policies to compare the agent with. No language model.

    pitt_budget: send backup to every PITT alert, in arrival order, until the budget runs out.
    pitt_unlimited: send backup to every PITT alert, ignoring the budget.
    paced: the budget reasoning in paced_choice, plus overdue escalation.
    """
    shift = ShiftReplay(start, hours)
    if policy == "pitt_unlimited":
        shift.budget = 10 ** 6
    cutoff = _reference()["alert_cutoff"]
    while not shift.finished():
        brief = shift.advance()
        for card in brief["new_calls"]:
            call = card["call_number"]
            score = float(load_stream().loc[call, "risk_score"])
            if policy == "paced":
                choice = paced_choice(shift, call, score, card["neighborhood"] in slow_areas())
                if choice == "backup":
                    shift.tool_request_backup(call, "paced")
                elif choice == "review":
                    shift.tool_flag_for_review(call, "paced")
            elif score >= cutoff:
                shift.tool_request_backup(call, "PITT alert")
        if policy == "paced":
            for w in brief["still_waiting"]:
                if w["overdue"]:
                    shift.tool_escalate_overdue(w["call_number"], "overdue")
        shift.approve_all()
    return shift.report()


def shift_starts(hour=16, every_days=1):
    """One shift start per day at the given hour, over the whole stream."""
    calls = load_stream()
    first, last = calls["time"].min().normalize(), calls["time"].max().normalize()
    return [d + pd.Timedelta(hours=hour) for d in pd.date_range(first, last - pd.Timedelta(days=1),
                                                                freq=f"{every_days}D")]


if __name__ == "__main__":
    start = shift_starts()[0]
    print(json.dumps(baseline(start), indent=1))
