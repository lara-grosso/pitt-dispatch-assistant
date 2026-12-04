"""A stand-in for the city's dispatch system (CAD): pushes calls to the agent one by one.

In a real deployment the agent would read events from SFFD's computer-aided dispatch (CAD)
system. This program plays that role. It runs on its own, keeps a clock, and appends events to
feed/cad_feed.jsonl as they happen; the agent side (cad_feed.py, the "CAD feed" page) reads
them as they arrive. The two sides share nothing else.

    python cad_simulator.py                                  # generate new calls, from now, 30x
    python cad_simulator.py --generate --busy 1.5            # a busier night than usual
    python cad_simulator.py --replay --start "2026-02-13 16:00" --speed 60   # a real 2026 shift

Two sources of calls:
  --replay     the real 2026 calls of one shift, in the order they arrived
  --generate   new calls, made up: arrivals follow the 2026 average for each hour of the day
               (times --busy), and each call copies a real 2026 call from the same hour as a
               template, with a new call number and time. Its outcome (when the ambulance arrives)
               comes from the template, so a generated night still has realistic waits.

Events, one JSON object per line:
  shift_start     {start, hours, speed, source}
  clock           {sim_time}                       a heartbeat, a few times a second
  call_received   {sim_time, call: {...}}          what a dispatcher's screen shows, never the outcome
  unit_on_scene   {sim_time, call_number}          the first ambulance has arrived
  shift_end       {sim_time}
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from pitt_tools import INPUTS
from shift_replay import calls_per_hour, load_stream

FEED = Path(__file__).parent / "feed" / "cad_feed.jsonl"
CARD = ["call_number", "received", "original_priority", "neighborhood"] + [c for c in INPUTS if c not in
                                                                          ("original_priority", "neighborhood")]
HEARTBEAT = 0.25   # real seconds between clock events


def jsonable(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    return v


def replay_calls(start, end):
    calls = load_stream()
    shift = calls[(calls["time"] >= start) & (calls["time"] < end)]
    out = []
    for _, row in shift.iterrows():
        card = {c: jsonable(row[c]) for c in CARD}
        card["received"] = row["time"].strftime("%Y-%m-%d %H:%M:%S")   # local time, as on the clock
        out.append((row["time"], card, row["arrival_time"]))
    return out


def generate_calls(start, end, busy=1.0, seed=None):
    """Poisson arrivals at the 2026 hourly average times busy; each call copies a real one."""
    rng = np.random.default_rng(seed)
    stream = load_stream()
    per_hour = calls_per_hour()
    out, t, n = [], start, 0
    while True:
        rate = max(per_hour.get(t.hour, 1.0) * busy, 0.1)          # calls per hour
        t = t + pd.Timedelta(hours=rng.exponential(1 / rate))
        if t >= end:
            return out
        pool = stream[stream["time"].dt.hour == t.hour]
        template = pool.iloc[rng.integers(len(pool))]
        n += 1
        card = {c: jsonable(template[c]) for c in CARD}
        card["call_number"] = f"SIM{t:%m%d}{n:04d}"
        card["received"] = t.strftime("%Y-%m-%d %H:%M:%S")
        card["template_call"] = template["call_number"]
        out.append((t.floor("s"), card, t.floor("s") + pd.Timedelta(minutes=float(template["actual_wait_min"]))))


def run(source, start, hours, speed, busy=1.0, seed=None, feed=FEED, quiet=False):
    start = pd.Timestamp(start)
    end = start + pd.Timedelta(hours=hours)
    calls = replay_calls(start, end) if source == "replay" else generate_calls(start, end, busy, seed)
    events = [(t, 0, {"type": "call_received", "call": card}) for t, card, _ in calls]
    events += [(arr, 1, {"type": "unit_on_scene", "call_number": card["call_number"]})
               for _, card, arr in calls if arr < end]
    events.sort(key=lambda e: (e[0], e[1]))

    feed.parent.mkdir(exist_ok=True)
    with open(feed, "w") as f:   # a new shift: start the feed afresh
        def emit(event, sim_time):
            event = {**event, "sim_time": sim_time.isoformat()}
            f.write(json.dumps(event) + "\n")
            f.flush()
            if not quiet and event["type"] != "clock":
                show(event)

        emit({"type": "shift_start", "start": start.isoformat(), "hours": hours, "speed": speed,
              "source": source, "busy": busy}, start)
        real0 = time.monotonic()
        i = 0
        while True:
            now = start + pd.Timedelta(seconds=(time.monotonic() - real0) * speed)
            while i < len(events) and events[i][0] <= min(now, end):
                emit(events[i][2], events[i][0])
                i += 1
            if now >= end:
                emit({"type": "shift_end"}, end)
                return len(calls)
            emit({"type": "clock"}, now.floor("s"))
            time.sleep(HEARTBEAT)


def show(event):
    t = event["sim_time"][11:19]
    if event["type"] == "call_received":
        c = event["call"]
        print(f"{t}  CALL      {c['call_number']}  {c['neighborhood']}, priority {c['original_priority']}, "
              f"{c['ambulances_busy']} ambulances busy", flush=True)
    elif event["type"] == "unit_on_scene":
        print(f"{t}  ON SCENE  {event['call_number']}", flush=True)
    else:
        print(f"{t}  {event['type'].upper()}", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = p.add_mutually_exclusive_group()
    g.add_argument("--replay", action="store_true", help="push the real 2026 calls of one shift")
    g.add_argument("--generate", action="store_true", help="push new, generated calls (the default)")
    p.add_argument("--start", help="shift start, e.g. '2026-02-13 16:00' (default: now)")
    p.add_argument("--hours", type=float, default=4)
    p.add_argument("--speed", type=float, default=30, help="simulated minutes per real minute")
    p.add_argument("--busy", type=float, default=1.0, help="call volume times the 2026 average (generate)")
    p.add_argument("--seed", type=int, help="random seed, for a repeatable generated night")
    a = p.parse_args()
    source = "replay" if a.replay else "generate"
    if source == "replay":
        start = pd.Timestamp(a.start or "2026-02-13 16:00")
    else:
        start = pd.Timestamp(a.start) if a.start else pd.Timestamp.now().floor("min")
    print(f"CAD simulator: {source} from {start:%a %d %b %Y %H:%M} for {a.hours:g} h at {a.speed:g}x -> {FEED}")
    n = run(source, start, a.hours, a.speed, a.busy, a.seed)
    print(f"Shift over: {n} calls pushed.")


if __name__ == "__main__":
    main()
