"""Live CAD feed: a simulated dispatch system pushes calls; the agent decides as they arrive.

The simulator (cad_simulator.py) is a separate program, as SFFD's dispatch system would be. It
can be started from this page or from a terminal. The agent side (cad_feed.py) reads its events
as they are written and decides with the same tools as the replay.
"""
import html
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app_common import footer  # noqa: E402
from cad_feed import FeedReader, follow, rule_decider  # noqa: E402
from cad_simulator import FEED  # noqa: E402
from live_feed import describe_tick  # noqa: E402

st.set_page_config(page_title="PITT live CAD feed", page_icon="📡", layout="wide")
KIND_LABEL = {"backup": "BACKUP", "overdue_backup": "OVERDUE", "review": "REVIEW"}
KIND_COLOR = {"backup": "#C13B1F", "overdue_backup": "#7A1E0E", "review": "#FF9466"}
st.markdown('<style>.pitt-card{border:1px solid #D8D3C8;border-radius:10px;padding:10px 14px;'
            'margin-bottom:8px;background:#FAF9F6;font-size:0.92rem}</style>', unsafe_allow_html=True)


def pill(kind):
    return (f'<span style="background:{KIND_COLOR[kind]};color:white;padding:2px 10px;'
            f'border-radius:999px;font-weight:700;font-size:0.8rem">{KIND_LABEL[kind]}</span>')


st.title("📡 Live CAD feed")
st.caption("A simulated dispatch system pushes 911 calls one by one; the agent decides each one as it arrives.")
st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#12233F", fillcolor="#FAF9F6"];
  sim [label="CAD simulator\\n(separate program)\\nnew calls, clock, ambulance arrivals"];
  feed [label="Event feed\\nfeed/cad_feed.jsonl", shape=cylinder];
  agent [label="Shift agent\\nscores, decides, logs", fillcolor="#FF9466"];
  disp [label="Dispatcher\\napproves", fillcolor="#C13B1F", fontcolor="white"];
  sim -> feed -> agent -> disp;
}
""", use_container_width=False)
st.caption("In a real deployment the simulator is replaced by SFFD's computer-aided dispatch (CAD) system; "
           "the agent side does not change.")

# ---------------------------------------------------------------- controls
c1, c2 = st.columns(2)
with c1:
    st.subheader("1 · The simulated dispatch system")
    source = st.radio("Calls", ["Generate new calls", "Replay a real 2026 shift"], horizontal=True)
    speed = st.select_slider("Speed (simulated minutes per real minute)", [1, 10, 30, 60, 120], value=30)
    hours = st.selectbox("Shift length (hours)", [1, 2, 4], index=1)
    if source == "Generate new calls":
        busy = st.select_slider("Call volume", [0.5, 1.0, 1.5, 2.0], value=1.0,
                                format_func=lambda b: f"{b:g}x a normal night")
        args = ["--generate", "--busy", str(busy)]
        st.caption("New calls, starting now. Arrivals follow the 2026 average for each hour; each call copies "
                   "a real 2026 call from the same hour, with a new number and time.")
    else:
        day = st.date_input("Day", pd.Timestamp("2026-02-13"), min_value=pd.Timestamp("2026-01-01"),
                            max_value=pd.Timestamp("2026-03-24"))
        hour = st.selectbox("Starts", list(range(24)), index=16, format_func=lambda h: f"{h:02d}:00")
        args = ["--replay", "--start", f"{day} {hour:02d}:00"]
    args += ["--hours", str(hours), "--speed", str(speed)]
with c2:
    st.subheader("2 · The agent")
    who = st.radio("Who decides", ["Rule stand-in (no API key)", "Claude (needs API key)"], horizontal=True)
    if who.startswith("Claude") and speed > 10:
        st.warning(f"Claude takes about 6 seconds per decision, which is {6 * speed / 60:.0f} simulated minutes "
                   f"at {speed}x. Use 10x or slower so its decisions stay timely.")
    st.markdown("Or run the simulator in a terminal and press **Connect only**:")
    st.code(f"python cad_simulator.py {' '.join(a if ' ' not in a else repr(a) for a in args)}", language="bash")

b1, b2 = st.columns([1, 1])
start_both = b1.button("▶ Start the simulator and the agent", type="primary")
connect_only = b2.button("Connect only (simulator already running)")


# ---------------------------------------------------------------- live board
def run_board(decide, skip_finished):
    clock_ph, metrics_ph = st.empty(), st.empty()
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Live feed")
        status_ph, feed_ph = st.empty(), st.empty()
    with right:
        st.subheader("Waiting for an ambulance")
        wait_ph = st.empty()
        st.subheader("Ambulances arriving")
        scene_ph = st.empty()
    entries, cards, scenes = [], {}, []
    status_ph.info("Waiting for the simulator to start a shift…")
    last_draw = [0.0]

    def draw_feed():
        feed_ph.markdown("".join(e for e in entries[:12]), unsafe_allow_html=True)

    def draw(shift, force=False):
        if not force and time.monotonic() - last_draw[0] < 0.2:
            return
        last_draw[0] = time.monotonic()
        t = shift.clock
        clock_ph.markdown(f'<div style="font-size:2.4rem;font-weight:700;color:#12233F">🕒 {t:%H:%M:%S}'
                          f'<span style="font-size:1rem;font-weight:400;color:#666"> · {t:%a %d %b %Y} · '
                          f'{shift.source}</span></div>', unsafe_allow_html=True)
        rows = []
        for w in sorted(shift.waiting(), key=lambda w: -w["waiting_min"]):
            m = w["waiting_min"]
            color = "#7A1E0E" if m >= 15 else "#C13B1F" if m >= 10 else "#12233F"
            rows.append(f'<tr><td>{w["call_number"]}</td><td>{html.escape(str(w["neighborhood"]))}</td>'
                        f'<td style="color:{color};font-weight:700;text-align:right">{m:.1f} min</td></tr>')
        wait_ph.markdown('<table style="width:100%">' + "".join(rows) + "</table>" if rows else "No one is waiting.",
                         unsafe_allow_html=True)
        scene_ph.markdown("<br>".join(scenes[:6]) or "None yet.", unsafe_allow_html=True)

    def draw_metrics(shift):
        s = shift.status()
        with metrics_ph.container():
            c = st.columns(4)
            c[0].metric("Calls so far", len(shift.rows))
            c[1].metric("Backups left", f"{s['backups_left']} of {s['backup_budget']}")
            c[2].metric("Escalated at 15 min", s["overdue_escalations"])
            c[3].metric("Slow-area backups still owed", s["slow_area_backups_still_owed"])

    def entry(card, body):
        head = (f'<b>{card["time"]:%H:%M:%S}</b> 📞 New call <b>{card["call_number"]}</b> · '
                f'{html.escape(str(card["neighborhood"]))} · priority {card["original_priority"]} · '
                f'{card["ambulances_busy"]} ambulances busy')
        return f'<div class="pitt-card">{head}<br>{body}</div>'

    def on_event(shift, event):
        kind = event["type"]
        if kind == "shift_start":
            status_ph.success(f"Connected: {shift.source}, {shift.hours:g} hours from {shift.start:%H:%M}.")
            draw_metrics(shift)
        elif kind == "call_received":
            c = event["call"]["call_number"]
            cards[c] = shift.rows[c]
            entries.insert(0, entry(cards[c], '<span style="color:#666">🤖 deciding…</span>'))
            draw_feed()
        elif kind == "unit_on_scene" and event["call_number"] in shift.rows:
            r = shift.rows[event["call_number"]]
            color = "#C13B1F" if r["actual_late"] else "#12233F"
            scenes.insert(0, f'{shift.clock:%H:%M:%S} 🚑 call {event["call_number"]}: '
                             f'<span style="color:{color}">{r["actual_wait_min"]:.1f} min</span>')
        draw(shift, force=kind != "clock")

    def on_decision(shift, brief, tick):
        scores, actions, note = describe_tick(tick)
        by_call = {}
        for a in actions:
            by_call.setdefault(a["call_number"], []).append(a)
        for card in brief["new_calls"]:
            c = card["call_number"]
            sc = scores.get(c)
            score = (f'PITT {sc["risk_score_percent"]}%' + (" · alert" if sc["alert"] else "")
                     + (" · slow area" if sc["slow_area"] else "")) if sc else "not scored"
            acts = [a for a in by_call.pop(c, []) if a["kind"] != "overdue_backup" and a["ok"]]
            dec = (" ".join(f'{pill(a["kind"])} {html.escape(a["reason"])}' for a in acts) if acts
                   else '<span style="color:#666">no action: standard dispatch</span>')
            lag = (shift.clock - cards[c]["time"]).total_seconds()
            body = f'🤖 {score} → {dec}<br><span style="color:#666;font-size:0.8rem">decided {lag:.0f} s after the call</span>'
            target = entry(cards[c], '<span style="color:#666">🤖 deciding…</span>')
            if target in entries:
                entries[entries.index(target)] = entry(cards[c], body)
        for c, acts in by_call.items():
            for a in acts:
                if a["ok"]:
                    entries.insert(0, f'<div class="pitt-card"><b>{shift.clock:%H:%M:%S}</b> 🤖 {pill(a["kind"])} call '
                                      f'<b>{c}</b>: {html.escape(a["reason"])}</div>')
        if note:
            entries.insert(0, f'<div style="color:#666;font-size:0.85rem;margin:-4px 0 10px 4px">📝 {html.escape(note)}</div>')
        draw_feed()
        draw_metrics(shift)

    began = time.monotonic()
    shift = follow(decide, reader=FeedReader(skip_finished=skip_finished), poll=0.2, on_event=on_event, on_decision=on_decision,
                   stop=lambda: time.monotonic() - began > 6 * 3600)
    if shift is None or not shift.finished():
        status_ph.warning("No shift arrived from the simulator.")
        return
    status_ph.success("End of shift.")
    rep = shift.report()
    st.subheader("End of shift: what happened")
    c = st.columns(5)
    c[0].metric("Calls", rep["calls"])
    c[1].metric("Late (10+ min)", rep["late_calls"])
    c[2].metric("Backups used", f"{rep['backups_sent']} of {rep['backup_budget']}")
    c[3].metric("Backups on late patients", rep["backups_on_late_calls"])
    c[4].metric("Escalated at 15 min", rep["overdue_escalations"])


if start_both or connect_only:
    if who.startswith("Claude"):
        from live_feed import live_decider
        from pitt_agent import DEFAULT_MODEL, make_client
        try:
            decide = live_decider(make_client(), DEFAULT_MODEL)
        except RuntimeError as exc:
            st.error(str(exc))
            st.stop()
    else:
        decide = rule_decider()
    if start_both:
        old = st.session_state.get("simulator")
        if old is not None and old.poll() is None:
            old.terminate()
        FEED.parent.mkdir(exist_ok=True)
        if FEED.exists():
            FEED.unlink()   # so the agent does not read the last shift's events
        log = open(FEED.parent / "simulator.log", "w")
        st.session_state.simulator = subprocess.Popen(
            [sys.executable, str(ROOT / "cad_simulator.py"), *args], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    run_board(decide, skip_finished=connect_only)

footer()
