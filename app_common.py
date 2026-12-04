"""Shared data and styling for the app pages. Every number shown comes from the saved outputs."""
import json
import statistics
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
REPO_URL = "https://github.com/msun-25/AI-Edge-Project"
DEMO_RUN = ROOT / "outputs" / "shift_runs" / "2026-02-13_1600.json"
POLICY_LABEL = {
    "pitt_unlimited": "Every PITT alert, no budget",
    "pitt_budget": "PITT alerts, first come, until the budget runs out",
    "paced": "The agent's rules written as code (pacing, floor, review, overdue)",
}

STYLE = """
<style>
.pitt-pill {display:inline-block; padding: 3px 12px; border-radius: 999px; color: white;
            font-weight: 700; letter-spacing: .03em; font-size: 0.8rem;}
.pitt-card {border: 1px solid #D8D3C8; border-radius: 10px; padding: 14px 18px;
            margin-bottom: 12px; background: #FAF9F6;}
</style>
"""


def footer():
    st.divider()
    st.caption(f"Code, tests and saved runs: [{REPO_URL.removeprefix('https://')}]({REPO_URL}) · "
               "15.071 The AI Edge, MIT Sloan, Fall 2026 · A decision aid: a dispatcher makes every decision.")


@st.cache_data
def policy_results():
    return pd.read_csv(ROOT / "outputs" / "shift_policy_results.csv")


@st.cache_data
def demo_run():
    return json.loads(DEMO_RUN.read_text()) if DEMO_RUN.exists() else None


def headline_numbers():
    """The few numbers the overview leads with, computed from the saved outputs."""
    r = policy_results()
    shifts = r["start"].nunique()
    paced = r[r.policy == "paced"]
    out = {
        "shifts": shifts,
        "alerts_per_shift": r.loc[r.policy == "pitt_unlimited", "backups_sent"].mean(),
        "overdue_per_shift": paced["overdue_escalations"].mean(),
        "overdue_share_20": paced["escalated_calls_that_waited_20_plus_min"].sum()
                            / max(1, paced["overdue_escalations"].sum()),
    }
    run = demo_run()
    if run:
        secs = [t["seconds"] for t in run["ticks"] if "seconds" in t and t.get("new_calls")]
        out["median_seconds"] = statistics.median(secs) if secs else None
        out["budget"] = run["report"]["backup_budget"]
    return out
