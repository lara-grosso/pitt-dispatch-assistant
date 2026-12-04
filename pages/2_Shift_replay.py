"""Shift agent: watch the PITT shift agent run a real 2026 dispatch shift.

Four modes:
  Live, saved run     the shift plays on a running clock; calls arrive in real time order and
                      the agent's recorded decisions appear as they were made. No API key.
  Live, Claude now    the same live view, but Claude decides each call as it arrives.
  Step by step        each click moves to the next event; you approve or reject each request.
  Full log            every briefing of a saved run, with all tool calls.

Saved runs come from evaluate_shift.py --agent (outputs/shift_runs/*.json).
"""
import html
import time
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
from live_feed import describe_tick, live_decider, saved_decider, waiting_at  # noqa: E402

st.set_page_config(page_title="PITT shift replay", page_icon="🚑", layout="wide")
KIND_LABEL = {"backup": "BACKUP", "overdue_backup": "OVERDUE", "review": "REVIEW"}
KIND_COLOR = {"backup": "#C13B1F", "overdue_backup": "#7A1E0E", "review": "#FF9466"}

st.title("🚑 PITT shift agent: replay a real shift")
st.caption("Real 2026 San Francisco priority 3 medical calls, replayed in the order they arrived. "
           "The agent never sees how long a patient waited until the ambulance arrives on the replay clock.")

runs_dir = ROOT / "outputs" / "shift_runs"
saved = sorted(runs_dir.glob("*.json")) if runs_dir.exists() else []
LIVE_SAVED, LIVE_NOW = "▶ Live: saved run (no API key)", "▶ Live: Claude decides now (API key)"
STEP, LOG = "Step by step: you approve (API key)", "Full log of a saved run"
mode = st.radio("Mode", [LIVE_SAVED, LIVE_NOW, STEP, LOG], horizontal=True, index=0 if saved else 1)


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


FRAME = 0.25   # seconds of real time between redraws of the clock


def live_view(start, hours, decide, speed, recorded):
    """Play the shift on a running clock. Calls appear when they arrive; the agent decides at once."""
    shift = ShiftReplay(pd.Timestamp(start), hours)
    clock_ph, metrics_ph = st.empty(), st.empty()
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Live feed")
        status_ph, feed_ph = st.empty(), st.empty()
    with right:
        st.subheader("Waiting for an ambulance")
        wait_ph = st.empty()
    feed = []

    def draw_clock(t):
        clock_ph.markdown(
            f'<div style="font-size:2.4rem;font-weight:700;color:#12233F">🕒 {t:%H:%M:%S}'
            f'<span style="font-size:1rem;font-weight:400;color:#666"> · {t:%a %d %b %Y} · '
            f'replay at {speed}x</span></div>', unsafe_allow_html=True)
        rows = []
        for w in sorted(waiting_at(shift, t), key=lambda w: -w["waiting_min"]):
            m = w["waiting_min"]
            color = "#7A1E0E" if m >= 15 else "#C13B1F" if m >= 10 else "#12233F"
            rows.append(f'<tr><td>{w["call_number"]}</td><td>{html.escape(w["neighborhood"])}</td>'
                        f'<td style="color:{color};font-weight:700;text-align:right">{m:.1f} min</td></tr>')
        wait_ph.markdown('<table style="width:100%">' + "".join(rows) + "</table>" if rows
                         else "No one is waiting.", unsafe_allow_html=True)

    def draw_metrics():
        s = shift.status()
        with metrics_ph.container():
            c = st.columns(4)
            c[0].metric("Calls so far", s["calls_so_far"])
            c[1].metric("Backups left", f"{s['backups_left']} of {s['backup_budget']}")
            c[2].metric("Escalated at 15 min", s["overdue_escalations"])
            c[3].metric("Slow-area backups still owed", s["slow_area_backups_still_owed"])

    def draw_feed():
        feed_ph.markdown("".join(feed[:12]), unsafe_allow_html=True)

    def call_entry(card, t, decision=None):
        head = (f'<b>{t:%H:%M:%S}</b> 📞 New call <b>{card["call_number"]}</b> · '
                f'{html.escape(card["neighborhood"])} · priority {card["initial_priority"]} · '
                f'{card["ambulances_busy"]} ambulances busy')
        body = decision or '<span style="color:#666">🤖 deciding…</span>'
        return f'<div class="pitt-card">{head}<br>{body}</div>'

    t = shift.clock
    draw_clock(t)
    draw_metrics()
    while not shift.finished():
        target = min(shift.next_event(), shift.end)
        real0, t0 = time.monotonic(), t   # the clock follows real elapsed time, so the speed holds
        while True:
            t = t0 + pd.Timedelta(seconds=(time.monotonic() - real0) * speed)
            if t >= target:
                break
            draw_clock(t)
            time.sleep(FRAME)
        t = target
        brief = shift.advance()
        draw_clock(t)
        if not shift.needs_agent(brief):
            continue
        cards = brief["new_calls"]
        for card in cards:
            feed.insert(0, call_entry(card, t))
        draw_feed()
        status_ph.info(f"🤖 The agent is deciding ({len(cards)} new call(s), "
                       f"{len(brief['still_waiting'])} waiting)…")
        began = time.monotonic()
        tick = decide(shift, brief)
        if recorded:
            time.sleep(0.6)
        shift.approve_all()   # a stand-in dispatcher approves every request in this view
        secs = tick.get("seconds", round(time.monotonic() - began, 1))
        scores, actions, note = describe_tick(tick)
        by_call = {}
        for a in actions:
            by_call.setdefault(a["call_number"], []).append(a)
        for i, card in enumerate(cards):
            c = card["call_number"]
            sc = scores.get(c)
            score = (f'PITT {sc["risk_score_percent"]}%' + (" · alert" if sc["alert"] else "")
                     + (" · slow area" if sc["slow_area"] else "")) if sc else "not scored"
            acts = [a for a in by_call.pop(c, []) if a["kind"] != "overdue_backup"]
            if acts:
                dec = " ".join(f'{pill(a["kind"])} {html.escape(a["reason"])}' for a in acts if a["ok"])
            else:
                dec = '<span style="color:#666">no action: standard dispatch</span>'
            feed[len(cards) - 1 - i] = call_entry(card, t, f"🤖 {score} → {dec}")
        for c, acts in by_call.items():   # escalations and actions on calls already waiting
            for a in acts:
                if a["ok"]:
                    feed.insert(0, f'<div class="pitt-card"><b>{t:%H:%M:%S}</b> 🤖 {pill(a["kind"])} call '
                                   f'<b>{c}</b>: {html.escape(a["reason"])}</div>')
        if note:
            feed.insert(0, f'<div style="color:#666;font-size:0.85rem;margin:-4px 0 10px 4px">📝 {html.escape(note)}</div>')
        status_ph.caption(f"Last decision took {secs:.1f} s" + (" (as recorded)" if recorded else ""))
        draw_feed()
        draw_metrics()
    status_ph.success("End of shift.")
    st.subheader("End of shift: what actually happened")
    show_report(shift.report())


# ---------------------------------------------------------------- live views
if mode in (LIVE_SAVED, LIVE_NOW):
    st.markdown('<style>.pitt-card{border:1px solid #D8D3C8;border-radius:10px;padding:10px 14px;'
                'margin-bottom:8px;background:#FAF9F6;font-size:0.92rem}</style>', unsafe_allow_html=True)
    speed = st.select_slider("Speed (replay minutes per real minute)", [30, 60, 120, 240], value=120,
                             help="At 120x a 4-hour shift plays in about 2.5 minutes: 2 minutes of clock, plus a pause while the agent decides each time.")
    if mode == LIVE_SAVED:
        if not saved:
            st.info("No saved runs yet. Run `python evaluate_shift.py --agent` with an API key to save one.")
            st.stop()
        choice = st.selectbox("Saved run", saved, format_func=lambda p: p.stem)
        run = json.loads(choice.read_text())
        st.caption(f"Recorded with {run['model']}: the decisions are the agent's own, replayed as they were made. "
                   "Requests are approved by a stand-in dispatcher.")
        if st.button("▶ Start the shift", type="primary"):
            live_view(run["start"], run["hours"], saved_decider(run), speed, recorded=True)
    else:
        stream = load_stream()
        days = sorted(stream["time"].dt.date.unique())
        c1, c2, c3 = st.columns(3)
        day = c1.selectbox("Day", days, index=days.index(pd.Timestamp("2026-02-13").date()))
        hour = c2.selectbox("Shift starts", list(range(24)), index=16, format_func=lambda h: f"{h:02d}:00")
        hours = c3.selectbox("Length (hours)", [1, 2, 4], index=2)
        st.caption("Claude decides each call as it arrives: about 6 seconds per decision and roughly $1-3 for a "
                   "4-hour shift. Requests are approved by a stand-in dispatcher; use Step by step to approve them yourself.")
        if st.button("▶ Start the shift", type="primary"):
            try:
                client = make_client()
            except RuntimeError as exc:
                st.error(str(exc))
                st.stop()
            model = os.environ.get("PITT_LLM_MODEL", DEFAULT_MODEL)
            live_view(pd.Timestamp(day) + pd.Timedelta(hours=hour), hours, live_decider(client, model),
                      speed, recorded=False)
    footer()
    st.stop()

# ---------------------------------------------------------------- full log of a saved run
if mode == LOG:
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
