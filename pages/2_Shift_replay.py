"""Shift replay: watch the PITT shift agent run a real 2026 dispatch shift.

Each click moves the clock to the next event: a new call, or a call reaching 15 minutes
without an ambulance. The agent scores the new calls, decides where to
spend the shift's backup budget, flags calls for review and escalates calls that have waited
too long. Backup requests wait here for the dispatcher (you) to approve or reject.

A run saved by evaluate_shift.py (outputs/shift_runs/*.json) can be played back without an
API key, which is safer for a recorded demo.
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets["ANTHROPIC_API_KEY"])
except Exception:
    pass

from pitt_agent import DEFAULT_MODEL, make_client  # noqa: E402
from shift_agent import run_tick  # noqa: E402
from shift_replay import ShiftReplay, load_stream  # noqa: E402
from app_common import footer  # noqa: E402

st.set_page_config(page_title="PITT shift replay", page_icon="🚑", layout="wide")
KIND_LABEL = {"backup": "BACKUP", "overdue_backup": "OVERDUE", "review": "REVIEW"}
KIND_COLOR = {"backup": "#C13B1F", "overdue_backup": "#7A1E0E", "review": "#FF9466"}

st.title("🚑 PITT shift agent: replay a real shift")
st.caption("Real 2026 San Francisco priority 3 medical calls, replayed in the order they arrived. "
           "The agent never sees how long a patient waited until the ambulance arrives on the replay clock.")

runs_dir = ROOT / "outputs" / "shift_runs"
saved = sorted(runs_dir.glob("*.json")) if runs_dir.exists() else []
mode = st.radio("Mode", ["Live agent (needs API key)", "Play back a saved run"], horizontal=True,
                index=1 if saved else 0)


def pill(kind):
    return (f'<span style="background:{KIND_COLOR[kind]};color:white;padding:2px 10px;'
            f'border-radius:999px;font-weight:700;font-size:0.8rem">{KIND_LABEL[kind]}</span>')


def show_report(report):
    cols = st.columns(5)
    cols[0].metric("Calls in shift", report["calls"])
    cols[1].metric("Backups sent / budget", f"{report['backups_sent']} / {report['backup_budget']}")
    cols[2].metric("Backups on calls that were late", report["backups_on_late_calls"])
    cols[3].metric("Slow-area backups", report["slow_area_backups"])
    cols[4].metric("Overdue escalations", report["overdue_escalations"])
    st.caption(f"{report['late_calls']} of {report['calls']} patients waited more than 10 minutes. "
               f"PITT alerted on {report['pitt_alerts_in_shift']} calls. "
               "This compares the agent's flags with what happened; it does not show that backup "
               "would have shortened any wait.")


# ---------------------------------------------------------------- playback of a saved run
if mode == "Play back a saved run":
    if not saved:
        st.info("No saved runs yet. Run `python evaluate_shift.py --agent` with an API key to save one.")
        st.stop()
    choice = st.selectbox("Saved run", saved, format_func=lambda p: p.stem)
    run = json.loads(choice.read_text())
    st.write(f"**Shift:** {run['start']} for {run['hours']} hours · model `{run['model']}`")
    n = len(run["ticks"])
    upto = st.slider("Replay clock (briefings shown)", 1, n, n)
    for tick in run["ticks"][:upto]:
        acts = [s for s in tick["steps"] if s["tool"] in ("request_backup", "escalate_overdue", "flag_for_review")]
        with st.expander(f"{tick['time']} · {len(acts)} actions · {tick['summary'][:90]}", expanded=bool(acts)):
            for s in acts:
                kind = {"request_backup": "backup", "escalate_overdue": "overdue_backup",
                        "flag_for_review": "review"}[s["tool"]]
                ok = "error" not in s["output"]
                st.markdown(f"{pill(kind)} call **{s['input']['call_number']}** — {s['input']['reason']}"
                            + ("" if ok else f" _(refused: {s['output']['error']})_"), unsafe_allow_html=True)
            for s in tick["steps"]:
                if s["tool"] == "write_log":
                    st.markdown(f"📝 _{s['input']['note']}_")
            with st.popover("All tool calls"):
                st.json(tick["steps"])
    if upto == n:
        st.subheader("End of shift: what actually happened")
        show_report(run["report"])
    footer()
    st.stop()

# ---------------------------------------------------------------- live agent
stream = load_stream()
days = sorted(stream["time"].dt.date.unique())
c1, c2, c3 = st.columns(3)
day = c1.selectbox("Day", days, index=days.index(pd.Timestamp("2026-02-13").date()))
hour = c2.selectbox("Shift starts", list(range(24)), index=16, format_func=lambda h: f"{h:02d}:00")
hours = c3.selectbox("Length (hours)", [2, 4, 6], index=1)

if st.button("Start shift") or "shift" not in st.session_state:
    st.session_state.shift = ShiftReplay(pd.Timestamp(day) + pd.Timedelta(hours=hour), hours)
    st.session_state.ticks = []

shift = st.session_state.shift
status = shift.status()
cols = st.columns(4)
cols[0].metric("Clock", status["clock"])
cols[1].metric("Backups left", f"{status['backups_left']} of {status['backup_budget']}")
cols[2].metric("Slow-area backups still owed", status["slow_area_backups_still_owed"])
cols[3].metric("Calls so far", status["calls_so_far"])


def step(n_ticks):
    try:
        client = make_client()
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()
    model = os.environ.get("PITT_LLM_MODEL", DEFAULT_MODEL)
    woken = 0
    while woken < n_ticks and not shift.finished():
        if n_ticks > 1:
            shift.approve_all()   # running ahead: the stand-in dispatcher approves everything
        brief = shift.advance()
        if shift.needs_agent(brief):   # skip marks where the ambulance had already arrived
            woken += 1
            with st.spinner(f"Agent working on the {shift.clock:%H:%M:%S} event..."):
                st.session_state.ticks.append(run_tick(shift, brief, client, model))


b1, b2 = st.columns(2)
if b1.button("Next event", type="primary", disabled=shift.finished()):
    step(1)
    st.rerun()
if b2.button("Run to end of shift (approve everything)", disabled=shift.finished()):
    step(10 ** 3)
    shift.approve_all()
    st.rerun()

pending = [a for a in shift.actions if a.status == "pending"]
if pending:
    st.subheader("Waiting for your approval")
    for a in pending:
        c = st.columns([6, 1, 1])
        c[0].markdown(f"{pill(a.kind)} call **{a.call_number}** ({a.time:%H:%M}) — {a.reason}",
                      unsafe_allow_html=True)
        if c[1].button("Approve", key=f"ok{a.call_number}{a.kind}"):
            shift.decide(a.call_number, True)
            st.rerun()
        if c[2].button("Reject", key=f"no{a.call_number}{a.kind}"):
            shift.decide(a.call_number, False)
            st.rerun()

left, right = st.columns([3, 2])
with left:
    st.subheader("Agent activity")
    for tick in reversed(st.session_state.ticks):
        acts = [s for s in tick["steps"] if s["tool"] in ("request_backup", "escalate_overdue", "flag_for_review")]
        with st.expander(f"{tick['time']} · {len(acts)} actions · {tick['summary'][:80]}", expanded=bool(acts)):
            for s in tick["steps"]:
                st.markdown(f"`{s['tool']}` {json.dumps(s['input'])[:160]}")
with right:
    st.subheader("Still waiting for an ambulance")
    waiting = shift.waiting()
    if waiting:
        st.dataframe(pd.DataFrame(waiting), hide_index=True, use_container_width=True)
    else:
        st.write("No one is waiting.")
    st.subheader("Shift log")
    for line in reversed(shift.log):
        st.markdown(f"**{line['time']}** {line['note']}")

if shift.finished():
    st.subheader("End of shift: what actually happened")
    show_report(shift.report())

footer()
