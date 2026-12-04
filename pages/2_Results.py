"""Results over every evening shift: where the agent adds value, in one number and one chart."""
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app_common import footer, policy_results  # noqa: E402
from shift_replay import ShiftReplay, load_stream  # noqa: E402

st.set_page_config(page_title="PITT results", page_icon="📊", layout="centered")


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
paced = r[r.policy == "paced"]
overdue = paced["overdue_escalations"].mean()
share = paced["escalated_calls_that_waited_20_plus_min"].sum() / max(1, paced["overdue_escalations"].sum())

st.title("📊 Does it help?")
st.caption(f"{shifts} real evening shifts (16:00-20:00), January to March 2026, calls the PITT model never "
           "saw in training. Averages per shift; 6 extra ambulances per shift.")

st.subheader("The biggest gain is after the call")
c = st.columns(2)
c[0].metric("Patients still waiting at 15 minutes", f"{overdue:.1f} per shift")
c[1].metric("Of those, went on to wait 20+ minutes", f"1 in {round(1 / share)}" if share else "none")
st.markdown("Today nobody is assigned to watch these patients. **The agent escalates each one the moment "
            "it reaches 15 minutes.**")

st.subheader("Choosing who gets the extra ambulances")
first_come = r.loc[r.policy == "pitt_budget", "backups_on_late_calls"].mean()
agent = paced["backups_on_late_calls"].mean()
best = hindsight_best(tuple(sorted(r["start"].unique())))
data = pd.DataFrame({
    "who": ["First come (today)", "The agent", "Best possible, knowing the whole shift"],
    "late": [first_come, agent, best], "color": ["#8A8A8A", "#C13B1F", "#12233F"]})
base = alt.Chart(data).encode(
    y=alt.Y("who:N", sort=None, title=None, axis=alt.Axis(labelFontSize=14, labelLimit=320)),
    x=alt.X("late:Q", title="Extra ambulances that reached a patient who was in fact late", scale=alt.Scale(domain=[0, 6])))
bars = base.mark_bar(height=34).encode(color=alt.Color("color:N", scale=None))
labels = base.mark_text(align="left", dx=6, fontSize=16, fontWeight="bold").encode(text=alt.Text("late:Q", format=".1f"))
st.altair_chart((bars + labels).properties(height=170), use_container_width=True)
st.markdown(f"Out of 6 per shift. Even knowing every call in advance would reach only {best - first_come:.1f} more "
            "late patients than first come, so there is little to gain here; the agent matches first come "
            "and also puts close calls on a review list.")

st.caption("Limits: a replay, so these are patients flagged, not waits shortened. Winter 2026 only. The budget, "
           "slow-area floor and 15-minute mark are assumptions for the city to set. "
           "We recommend a 3-month shadow pilot alongside dispatchers.")
footer()
