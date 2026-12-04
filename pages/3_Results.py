"""Results: the shift policies over every evening shift, and the agent's demo shift."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app_common import POLICY_LABEL, STYLE, demo_run, footer, policy_results  # noqa: E402
from shift_replay import ShiftReplay, load_stream  # noqa: E402

st.set_page_config(page_title="PITT results", page_icon="📊", layout="centered")
st.markdown(STYLE, unsafe_allow_html=True)


@st.cache_data
def hindsight_best(starts):
    """Late patients reached if the budget went to the shift's highest-scoring calls, chosen
    knowing every call of the shift in advance (but not how each one ended)."""
    calls = load_stream()
    best = []
    for start in starts:
        shift = ShiftReplay(start)
        c = calls[(calls["time"] >= shift.start) & (calls["time"] < shift.end)]
        best.append(int(c.nlargest(shift.budget, "risk_score")["actual_late"].sum()))
    return sum(best) / len(best)


r = policy_results()
shifts = r["start"].nunique()
st.title("📊 Results")
st.caption(f"{shifts} evening shifts (16:00-20:00), 1 January to 24 March 2026: real calls the PITT model "
           "never saw in training. Averages per shift. Budget: 6 early backups per shift.")

cols = {"backups_sent": "Backups sent", "backups_on_late_calls": "Backups on patients who were late",
        "late_calls_flagged": "Late patients flagged (backup or review)",
        "overdue_escalations": "Patients escalated at 15 min"}
short = {"pitt_unlimited": "Every alert, no budget", "pitt_budget": "First come (today's rule)",
         "paced": "The agent's rules"}
table = r.groupby("policy")[list(cols)].mean().reindex(list(short)).rename(index=short, columns=cols).T
st.table(table.map(lambda v: f"{v:.1f}"))
st.caption(" · ".join(f"**{short[k]}**: {POLICY_LABEL[k]}" for k in short))

paced = r[r.policy == "paced"]
share = paced["escalated_calls_that_waited_20_plus_min"].sum() / max(1, paced["overdue_escalations"].sum())
best = hindsight_best(tuple(sorted(r["start"].unique())))
first_come = r.loc[r.policy == "pitt_budget", "backups_on_late_calls"].mean()

st.subheader("What this shows")
st.markdown(
    f"- **Choosing among alerts has limited upside.** Even knowing every call of the shift in advance, "
    f"backing up the 6 highest scores would reach {best:.1f} late patients per shift; first come reaches {first_come:.1f}.\n"
    f"- **The bigger gain is after the call.** About {paced['overdue_escalations'].mean():.0f} patients per "
    f"shift are still waiting at 15 minutes, and **{share:.0%} of them went on to wait 20 minutes or more**. "
    "Today nobody is assigned to watch them; the agent escalates each one the moment it reaches 15 minutes.\n"
    "- **Flagging widens the net.** Putting close calls on a review list flags "
    f"{paced['late_calls_flagged'].mean():.1f} late patients per shift, against "
    f"{r.loc[r.policy == 'pitt_budget', 'late_calls_flagged'].mean():.1f} for first come."
)

run = demo_run()
if run:
    rep = run["report"]
    st.subheader("The agent itself, on one real shift")
    st.caption(f"{run['start'][:16]}, model {run['model']}. The rows above are the agent's rules written as "
               "code; this is the language-model agent making the calls itself.")
    c = st.columns(4)
    c[0].metric("Calls", rep["calls"], help=f"{rep['late_calls']} of them late")
    c[1].metric("Backups used", f"{rep['backups_sent']} of {rep['backup_budget']}")
    c[2].metric("On late patients", rep["backups_on_late_calls"])
    c[3].metric("Escalated at 15 min", rep["overdue_escalations"])
    st.markdown("One shift shows how the agent behaves, not that it beats the rule. Watch it on the "
                "**Shift agent** page.")
    st.page_link("pages/2_Shift_replay.py", label="Open the shift agent", icon="🚑")

st.subheader("Limits")
st.markdown(
    "- A replay: decisions don't change what happened, so these are patients flagged, not waits shortened.\n"
    "- Winter 2026 only, and the language-model agent was run on one shift; more runs are needed.\n"
    "- The budget share, slow-area floor and 15-minute mark are assumptions for the city to set."
)
footer()
