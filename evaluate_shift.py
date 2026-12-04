"""Evaluate shift policies over many real 2026 shifts, and optionally run the agent.

    python evaluate_shift.py                 # policies without a language model, every day
    python evaluate_shift.py --agent         # also run the agent on the demo shift
    python evaluate_shift.py --agent --shifts 10   # the agent on 10 shifts (costs API calls)

One 4-hour evening shift (16:00-20:00) per day, 1 January to 24 March 2026.

Policies compared:
  pitt_unlimited   back up every PITT alert, no budget (the Project 1 cut-off on its own)
  pitt_budget      back up PITT alerts in arrival order until the budget runs out
  paced            budget pacing, slow-area floor, review list and overdue escalation, as a
                   written rule (what the agent is asked to do, without the judgement)
  agent            the language-model shift agent (with --agent)

Writes outputs/shift_policy_results.csv and saves each agent run to outputs/shift_runs/.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from shift_replay import baseline, shift_starts

OUTPUTS = Path(__file__).parent / "outputs"
DEMO_SHIFT = "2026-02-13 16:00"


def jsonable(x):
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return str(x)


def run_agent(start, hours=4):
    from shift_agent import run_shift
    import os
    from pitt_agent import DEFAULT_MODEL
    model = os.environ.get("PITT_LLM_MODEL", DEFAULT_MODEL)
    shift, ticks = run_shift(start, hours, model=model, verbose=True)
    report = shift.report()
    run = {"start": str(start), "hours": hours, "model": model, "ticks": ticks,
           "log": shift.log, "report": report,
           "actions": [{"time": f"{a.time:%H:%M}", "call_number": a.call_number, "kind": a.kind,
                        "reason": a.reason, "status": a.status} for a in shift.actions]}
    folder = OUTPUTS / "shift_runs"
    folder.mkdir(parents=True, exist_ok=True)
    name = pd.Timestamp(start).strftime("%Y-%m-%d_%H%M")
    (folder / f"{name}.json").write_text(json.dumps(run, indent=1, default=jsonable))
    return report


def summarize(results):
    cols = ["backups_sent", "backups_on_late_calls", "slow_area_backups", "reviews",
            "late_calls_flagged", "overdue_escalations", "escalated_calls_that_waited_20_plus_min"]
    table = results.groupby("policy")[cols].mean().round(2)
    table["backup_hit_rate"] = (results.groupby("policy")["backups_on_late_calls"].sum()
                                / results.groupby("policy")["backups_sent"].sum()).round(3)
    return table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", action="store_true", help="also run the language-model agent")
    parser.add_argument("--shifts", type=int, default=1, help="how many shifts to give the agent")
    args = parser.parse_args()

    starts = shift_starts(hour=16)
    rows = []
    for policy in ["pitt_unlimited", "pitt_budget", "paced"]:
        for start in starts:
            rows.append({"policy": policy, "start": str(start), **baseline(start, policy=policy)})
    if args.agent:
        agent_starts = [pd.Timestamp(DEMO_SHIFT)] + [s for s in starts if s != pd.Timestamp(DEMO_SHIFT)]
        step = max(1, len(agent_starts) // args.shifts)
        for start in agent_starts[::step][:args.shifts]:
            print(f"\nAgent shift {start}")
            rows.append({"policy": "agent", "start": str(start), **run_agent(start)})

    results = pd.DataFrame(rows)
    OUTPUTS.mkdir(exist_ok=True)
    results.to_csv(OUTPUTS / "shift_policy_results.csv", index=False)
    print(f"\n{len(starts)} shifts of 4 hours (16:00-20:00), averages per shift:\n")
    print(summarize(results).to_string())
    if args.agent and args.shifts < len(starts):
        print("\nThe agent ran on fewer shifts than the other policies; compare the same shifts with "
              "results[results.start.isin(agent shifts)].")


if __name__ == "__main__":
    main()
