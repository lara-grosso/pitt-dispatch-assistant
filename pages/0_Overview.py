"""Overview: what the project is, for SFFD EMS dispatch leadership, and where to look next."""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app_common import REPO_URL, STYLE, footer, headline_numbers  # noqa: E402

st.set_page_config(page_title="PITT shift agent", page_icon="🚑", layout="centered")
st.markdown(STYLE, unsafe_allow_html=True)

n = headline_numbers()

st.title("🚑 The PITT shift agent")
st.caption("For San Francisco Fire Department EMS Dispatch Leadership · 15.071 The AI Edge, Project 2 · "
           "Amy, Koushik, Lara, Rakesh, Suraj")

st.markdown(
    "Last term we built **PITT** (Patients In Time Tool), a model that scores each priority 3 medical "
    "call for the risk that the first ambulance arrives more than 10 minutes after the 911 call. "
    f"But a score alone doesn't run a shift: on an evening shift PITT raises about "
    f"**{n['alerts_per_shift']:.0f} alerts** for about **{n.get('budget', 6)} early backups**, and nobody "
    "is watching the patients still waiting after dispatch."
)
st.markdown(
    "This project turns PITT into an **AI agent that watches the whole shift**. It is woken the moment "
    "each call arrives, decides what to look into, spends the shift's limited backup budget where delays "
    "are most likely, and escalates any patient still waiting at 15 minutes. "
    "**A dispatcher approves every request.**"
)

c = st.columns(3)
if n.get("median_seconds") is not None:
    c[0].metric("From call to decision", f"{n['median_seconds']:.0f} sec", help="Median on the demo shift, Fri 13 Feb 2026")
c[1].metric("Patients still waiting at 15 min", f"{n['overdue_per_shift']:.1f} per shift",
            help=f"Average over {n['shifts']} evening shifts, Jan-Mar 2026")
c[2].metric("Of those, waited 20+ min", f"{n['overdue_share_20']:.0%}",
            help="Share of the overdue patients who went on to wait 20 minutes or more")

st.subheader("How it works")
st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#12233F", fillcolor="#FAF9F6"];
  edge [color="#12233F"];
  event [label="A new call arrives,\\nor a patient reaches 15 min"];
  agent [label="Shift agent (Claude)\\nlooks, decides, writes a log line", fillcolor="#FF9466"];
  tools [label="Tools: PITT score, area history,\\npolicy search, shift budget"];
  disp  [label="Dispatcher\\napproves or rejects", fillcolor="#C13B1F", fontcolor="white"];
  event -> agent; agent -> tools [dir=both]; agent -> disp;
}
""")
st.markdown(
    "- **Look:** scores new calls with the Project 1 model, checks the area's past delays, searches five policy documents.\n"
    "- **Act:** requests backup from the shift budget, escalates patients waiting 15+ minutes, flags close calls for review.\n"
    "- **Remember:** writes a log line each time and reads it back next time, so it can plan the rest of the shift.\n"
    "- **Limits in code:** it cannot overspend the budget and never sees how a call ends. The slow-area floor is tracked every time."
)

st.subheader("Explore")
st.page_link("pages/2_Shift_replay.py", label="**Shift agent**: replay a real 2026 evening shift and approve its requests", icon="🚑")
st.page_link("pages/4_CAD_feed.py", label="**Live CAD feed**: a simulated dispatch system pushes new calls; the agent decides as they arrive", icon="📡")
st.page_link("pages/1_Single_call.py", label="**Single-call assistant**: how the agent explains one call, on 12 test calls", icon="📞")
st.page_link("pages/3_Results.py", label=f"**Results**: {n['shifts']} evening shifts, compared with today's first-come rule", icon="📊")

st.subheader("What it can't show yet")
st.markdown(
    "It is a **replay**: its decisions don't change what happened, so we show which patients it would flag, "
    "not that backup shortens the wait. It inherits PITT's errors, and it has been tested on winter 2026 only. "
    "We recommend a **3-month shadow pilot** alongside dispatchers before it acts on real calls."
)
footer()
