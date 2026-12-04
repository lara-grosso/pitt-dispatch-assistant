"""The main page: a real 2026 evening shift plays on a clock; the agent decides each call as it arrives.

The calls are the real ones of Friday 13 February 2026, 16:00-20:00, in the order they arrived.
The decisions are Claude's own, recorded by evaluate_shift.py --agent and replayed through the
same tools (live_feed.saved_decider), so it needs no API key.
"""
import html
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app_common import demo_run, footer, policy_results  # noqa: E402
from live_feed import describe_tick, saved_decider, waiting_at  # noqa: E402
from shift_replay import ShiftReplay  # noqa: E402

SPEED = 120    # simulated minutes per real minute: a 4-hour shift in about 2½ minutes with the pauses
FRAME = 0.25   # real seconds between redraws
NAVY, RED, DARK_RED, ORANGE, GREY = "#12233F", "#C13B1F", "#7A1E0E", "#E8833A", "#8A8A8A"
LOOK = {"backup": ("SEND BACKUP", RED), "review": ("REVIEW", ORANGE),
        "overdue_backup": ("ESCALATE", DARK_RED), "none": ("STANDARD", GREY)}

st.set_page_config(page_title="PITT shift agent", page_icon="🚑", layout="wide")
st.markdown("""<style>
.card {border-left: 6px solid; border-radius: 8px; padding: 8px 14px; margin-bottom: 8px;
       background: #FAF9F6; font-size: 1rem}
.pill {display: inline-block; color: white; font-weight: 700; font-size: .78rem; padding: 2px 10px;
       border-radius: 999px; margin-right: 8px; letter-spacing: .03em}
.muted {color: #777; font-size: .85rem}
.dot {font-size: 2.4rem; letter-spacing: 4px; line-height: 1}
.slim {padding: 3px 14px; font-size: .9rem; opacity: .75}
.block-container {padding-top: 2.5rem}
</style>""", unsafe_allow_html=True)


def pill(kind):
    label, color = LOOK[kind]
    return f'<span class="pill" style="background:{color}">{label}</span>'


def card(kind, text, why=""):
    color = LOOK[kind][1]
    tip = f' title="{html.escape(why, quote=True)}"' if why else ""
    slim = " slim" if kind == "none" else ""   # routine calls stay small, so the actions stand out
    return f'<div class="card{slim}" style="border-color:{color}"{tip}>{pill(kind)}{text}</div>'


st.title("🚑 PITT: an AI agent for the 911 ambulance queue")
st.markdown("911 calls arrive one by one. The agent decides, on the spot, which patients get one of "
            "the shift's few **extra ambulances**, and escalates anyone still waiting at 15 minutes. "
            "A dispatcher approves every request.")
st.markdown(f"{pill('backup')} likely to wait too long: send a backup &nbsp; {pill('review')} close call: "
            f"a dispatcher takes a look &nbsp; {pill('overdue_backup')} waiting 15 min: "
            f"act now &nbsp; {pill('none')} normal dispatch", unsafe_allow_html=True)

run = demo_run()
if run is None:
    st.error("The saved run is missing: outputs/shift_runs/2026-02-13_1600.json")
    st.stop()
start = pd.Timestamp(run["start"])
st.caption(f"Real calls from {start:%A %d %B %Y}, {start:%H:%M}-{start + pd.Timedelta(hours=run['hours']):%H:%M}, "
           f"in the order they arrived. Every decision was made by Claude ({run['model']}) the moment the call came in; "
           "it is replayed here as it happened. The 4-hour shift plays in about 2½ minutes.")

if not st.button("▶ Start the shift", type="primary"):
    footer()
    st.stop()

# ---------------------------------------------------------------- the board
shift = ShiftReplay(start, run["hours"])
decide = saved_decider(run)
top_left, top_right = st.columns([3, 2])
clock_ph, budget_ph = top_left.empty(), top_right.empty()
left, right = st.columns([3, 2])
left.subheader("📞 Calls coming in")
feed_ph = left.empty()
right.subheader("⏱ Waiting for an ambulance")
wait_ph = right.empty()
feed = []


def draw(t):
    clock_ph.markdown(f'<div style="font-size:3.4rem;font-weight:800;color:{NAVY};line-height:1.1">🕒 {t:%H:%M}</div>'
                      f'<div class="muted">{t:%A %d %B %Y} · {len(shift.seen)} calls so far</div>',
                      unsafe_allow_html=True)
    rows = []
    for w in sorted(waiting_at(shift, t), key=lambda w: -w["waiting_min"])[:8]:
        m = w["waiting_min"]
        color = DARK_RED if m >= 15 else RED if m >= 10 else NAVY
        rows.append(f'<tr><td>{html.escape(w["neighborhood"])}</td><td style="text-align:right;color:{color};'
                    f'font-weight:700;white-space:nowrap">{m:.0f} min</td></tr>')
    wait_ph.markdown('<table style="width:100%;font-size:1rem">' + "".join(rows) + "</table>"
                     if rows else '<span class="muted">No one is waiting.</span>', unsafe_allow_html=True)


def draw_budget():
    s = shift.status()
    left_n, total = s["backups_left"], s["backup_budget"]
    dots = f'<span style="color:{RED}">' + "●" * left_n + f'</span><span style="color:#D8D3C8">' + "●" * (total - left_n) + "</span>"
    budget_ph.markdown(f'<div style="text-align:right"><div class="muted">Extra ambulances this shift</div>'
                       f'<div class="dot">{dots}</div><div style="font-weight:700;font-size:1.2rem">{left_n} of {total} left</div></div>',
                       unsafe_allow_html=True)


def draw_feed():
    feed_ph.markdown("".join(feed[:14]), unsafe_allow_html=True)


t = shift.clock
draw(t)
draw_budget()
while not shift.finished():
    target = min(shift.next_event(), shift.end)
    real0, t0 = time.monotonic(), t   # the clock follows real time, so the speed holds
    while True:
        t = t0 + pd.Timedelta(seconds=(time.monotonic() - real0) * SPEED)
        if t >= target:
            break
        draw(t)
        time.sleep(FRAME)
    t = target
    brief = shift.advance()
    draw(t)
    if not shift.needs_agent(brief):
        continue
    cards = brief["new_calls"]
    for c in cards:
        feed.insert(0, f'<div class="card" style="border-color:#D8D3C8"><b>{t:%H:%M}</b> &nbsp;{html.escape(c["neighborhood"])}'
                       f' &nbsp;<span class="muted">🤖 deciding…</span></div>')
    draw_feed()
    tick = decide(shift, brief)
    time.sleep(0.6)
    shift.approve_all()   # a stand-in dispatcher approves every request
    scores, actions, _ = describe_tick(tick)
    by_call = {}
    for a in actions:
        if a["ok"]:
            by_call.setdefault(a["call_number"], []).append(a)
    for i, c in enumerate(cards):
        n = c["call_number"]
        sc = scores.get(n)
        acts = [a for a in by_call.pop(n, []) if a["kind"] != "overdue_backup"]
        kind = acts[0]["kind"] if acts else "none"
        risk = f'risk {sc["risk_score_percent"]:.0f}%' + (" · slow area" if sc["slow_area"] else "") if sc else ""
        feed[len(cards) - 1 - i] = card(kind, f'<b>{t:%H:%M}</b> &nbsp;{html.escape(c["neighborhood"])} '
                                              f'<span class="muted">&nbsp;{risk}</span>',
                                        acts[0]["reason"] if acts else "")
    names = {w["call_number"]: w["neighborhood"] for w in waiting_at(shift, t)}
    for n, acts in by_call.items():   # patients already waiting: escalations at 15 minutes
        for a in acts:
            where = html.escape(names.get(n, "A"))
            feed.insert(0, card(a["kind"], f'<b>{t:%H:%M}</b> &nbsp;{where} patient has waited 15 min with no ambulance',
                                a["reason"]))
    draw_feed()
    draw_budget()

rep = shift.report()
st.success(f"**End of shift.** {rep['calls']} calls; {rep['late_calls']} patients waited more than 10 minutes. "
           f"The agent sent {rep['backups_sent']} of {rep['backup_budget']} extra ambulances "
           f"({rep['backups_on_late_calls']} to patients who were in fact late), asked a dispatcher to review "
           f"{rep['reviews']} close calls, and escalated {rep['overdue_escalations']} patients at 15 minutes.")
st.page_link("pages/2_Results.py", label=f"How does this compare over {policy_results()['start'].nunique()} evening shifts? See the results", icon="📊")
footer()
