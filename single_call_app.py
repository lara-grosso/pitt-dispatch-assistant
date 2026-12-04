"""The single-call assistant: the agent explains one call to a dispatcher.

Not part of the main app any more. Run it on its own:  streamlit run single_call_app.py

This wraps the exact same agent used in demo.ipynb and evaluate.py (pitt_agent.run_assistant)
in a page a dispatcher-leadership audience can click through, instead of a notebook. No
agent logic lives here -- this file only displays calls and renders the agent's answer.
"Saved answer" shows the answer recorded by evaluate.py, so it works without an API key.
"""
import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# On Streamlit Community Cloud the key is set as a Secret in the app's dashboard, never
# committed to the repo. Locally there's no secrets.toml at all, so st.secrets itself
# raises -- in that case we just fall back to the .env file next to this script.
try:
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets["ANTHROPIC_API_KEY"])
except Exception:
    pass

from pitt_agent import run_assistant, make_client  # noqa: E402
from pitt_tools import DAYS  # noqa: E402
from app_common import footer  # noqa: E402

st.set_page_config(page_title="PITT single-call assistant", page_icon="📞", layout="centered")

PILL_COLOR = {"BACKUP": "#C13B1F", "REVIEW": "#FF9466", "STANDARD": "#12233F"}

st.markdown(
    """
    <style>
    .block-container {max-width: 760px;}
    .pitt-pill {display:inline-block; padding: 4px 14px; border-radius: 999px;
                color: white; font-weight: 700; letter-spacing: .03em; font-size: 0.85rem;}
    .pitt-card {border: 1px solid #D8D3C8; border-radius: 10px; padding: 16px 20px;
                margin-bottom: 14px; background: #FAF9F6;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📞 Single-call assistant")
st.caption(
    "15.071 The AI Edge · Project 2 · San Francisco Fire Department, EMS Dispatch Leadership. "
    "The first version of the agent: it explains one call at a time."
)
st.write(
    "PITT scores how likely a priority-3 call is to wait more than ten minutes for an "
    "ambulance. This agent takes that score, checks the neighborhood's recent history and "
    "department policy, and writes the dispatcher a recommendation in plain English."
)

try:
    sample_calls = pd.read_csv(ROOT / "assets" / "sample_calls.csv", dtype=str)
except FileNotFoundError:
    st.error("assets/sample_calls.csv not found — run this from the project2 folder.")
    st.stop()

options = {
    f"{row.call_number} — {row.neighborhood}, {DAYS[int(row.day_of_week)]} "
    f"{row.hour}:00 ({row.why_chosen})": row.call_number
    for row in sample_calls.itertuples()
}
st.caption("The 12 calls were chosen to cover each situation: clear alerts, false alarms, scores just "
           "above and below the cut-off, slow areas without an alert, and low-risk calls.")
label = st.selectbox("Choose one of the 12 evaluation calls", list(options.keys()))
call_number = options[label]
call = sample_calls.set_index("call_number").loc[call_number]

saved_path = ROOT / "outputs" / "evaluation_results.csv"
saved = pd.read_csv(saved_path, dtype={"call_number": str}).set_index("call_number") if saved_path.exists() else None
mode = st.radio("Answer", ["Saved answer (no API key)", "Ask the agent now (needs API key)"], horizontal=True,
                index=0 if saved is not None else 1)


def outcome():
    late = call["actual_late"] == "1"
    st.markdown(f"**What actually happened:** the first ambulance arrived after "
                f"**{float(call['actual_wait_min']):.1f} minutes**" + (" (late)." if late else " (on time)."))


if mode.startswith("Saved"):
    if saved is None or call_number not in saved.index:
        st.info("No saved answer for this call. Run `python evaluate.py` with an API key to record one.")
        st.stop()
    row = saved.loc[call_number]
    rec = row["recommended"] if isinstance(row["recommended"], str) else "—"
    st.markdown(f'<span class="pitt-pill" style="background:{PILL_COLOR.get(rec, "#12233F")}">{rec}</span>',
                unsafe_allow_html=True)
    st.markdown(f"```\n{row['answer']}\n```")
    checks = ["recommendation_matches_rule", "risk_quoted_correctly", "within_word_limit",
              "no_unsupported_numbers", "cites_retrieved_document"]
    passed = sum(bool(row[c]) for c in checks)
    st.caption(f"Automatic checks passed: {passed} of {len(checks)} · {int(row['words'])} words · "
               f"{int(row['tool_calls'])} tool calls")
    outcome()
    footer()
    st.stop()

run = st.button("Get recommendation", type="primary")

if run:
    try:
        with st.spinner("Checking risk score, area history, and policy..."):
            client = make_client()
            result = run_assistant(call_number, client=client)
    except RuntimeError as exc:
        st.error(str(exc))
        st.info(
            "This app needs an Anthropic API key. On Streamlit Community Cloud, add it under "
            "**App settings → Secrets** as `ANTHROPIC_API_KEY = \"sk-ant-...\"`."
        )
        st.stop()

    facts = result["facts"]
    st.subheader(f"Call {call_number}")
    cols = st.columns(4)
    cols[0].metric("Neighborhood", facts["neighborhood"])
    cols[1].metric("Hour", f"{facts['hour']:02d}:00")
    cols[2].metric("Ambulances busy", facts["ambulances_busy"])
    cols[3].metric("Initial priority", facts["initial_priority"])

    rec = result["recommendation"] or "—"
    color = PILL_COLOR.get(rec, "#12233F")
    st.markdown(
        f'<span class="pitt-pill" style="background:{color}">{rec}</span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"```\n{result['answer']}\n```")

    with st.expander(f"How it got there — {len(result['trace'])} tool calls"):
        for step in result["trace"]:
            st.markdown(f"**{step['tool']}**`({step['input']})`")
            st.json(step["output"])

    if not result["finished"]:
        st.warning("The agent did not finish within its step limit for this call.")
    outcome()

footer()
