# PITT shift agent

15.071 The AI Edge (MIT Sloan), Fall 2026 · Project 2 · Team: Amy, Koushik, Lara, Rakesh, Suraj

An AI agent that watches a San Francisco Fire Department dispatch shift and decides where to spend a limited budget of early backups. It builds on Project 1's PITT (Patients In Time Tool), which scores each priority 3 medical call for the risk that the first ambulance takes more than 10 minutes to arrive.

## Architecture

```
event: a new call, or a call reaching 15 min ──> briefing: new calls, calls still waiting, budget left, recent log
                                        │
                                        ▼
                          Claude (shift agent, shift_agent.py)
            reads ─┬─ score_calls        PITT model on the new calls
                   ├─ call_details       one call's record
                   ├─ get_area_history   late rates by neighbourhood and hour, 2022-2024
                   └─ search_guidance    retrieval over 5 policy documents (knowledge/)
            acts  ─┬─ request_backup     uses the shift budget ──> dispatcher approves or rejects
                   ├─ escalate_overdue   call waiting 15+ min, outside the budget
                   ├─ flag_for_review    slow-area or close calls
                   └─ write_log          memory carried to the next briefing
```

- **Budget:** 20% of the calls expected in the shift (the Project 1 alert budget). **Slow-area floor:** a quarter of the budget goes to neighbourhoods where half or more of past calls were late. The tools enforce the budget, so the agent cannot overspend. The floor is reported in every briefing and the agent is told to honour it, but the code does not force it.
- **No look-ahead:** the replay shows a call only after it arrives, and its outcome only once the ambulance arrives on the replay clock (`tests/test_shift_offline.py` checks this).
- **Data:** 11,820 real priority 3 calls, 1 Jan to 24 Mar 2026 (`assets/shift_calls.csv.gz`). These are Project 1 test calls, never used for training. `build_shift_data.py` rebuilds every PITT feature from the Project 1 data and checks that 12 known calls match exactly.
- **Live CAD feed:** `cad_simulator.py` stands in for the city's dispatch system (CAD). It runs as its own program and pushes events (new call, ambulance on scene, clock) to `feed/cad_feed.jsonl`, either replaying a real 2026 shift or generating new calls (2026 hourly volumes, each call copied from a real one at the same hour). `cad_feed.py` is the agent's side: it reads the events as they arrive, scores each call and decides. In a deployment only the simulator would be swapped for the real CAD feed.
- **Single-call assistant:** the earlier version, which explains one call, is still in `pitt_agent.py` and `pages/1_Single_call.py`. See `docs/single_call_assistant.md`.

## Results: 82 evening shifts (16:00-20:00), averages per shift

| Policy | Backups (budget 6) | Backups on calls that were late | Late calls flagged | Overdue escalations |
|---|---|---|---|---|
| Every PITT alert, no budget | 7.8 | 4.9 | 4.9 | 0 |
| PITT alerts, first come, until budget runs out | 5.3 | 3.3 | 3.3 | 0 |
| Written budget rule (pacing, floor, review, overdue) | 5.0 | 3.3 | 5.6 | 3.2 |

- PITT raises about 7.8 alerts per shift against a budget of 6, so someone has to choose. Picking the best 6 alerts with hindsight would catch 3.9 late calls; first come catches 3.3. Choosing well among alerts has limited upside.
- The larger gain is watching calls after dispatch: about three calls per shift are still waiting at 15 minutes, and **one in three of them went on to wait 20 minutes or more**.

**Shift agent, demo shift (Fri 13 Feb 2026, 16:00-20:00, Claude Sonnet 5.5):** 33 calls, 13 late, 11 PITT alerts for a budget of 6. The agent is woken the moment each call arrives and decides in a median of 6 seconds (longest 10). It used 5 of 6 backups, 2 of them on calls that turned out late (first come: 2), 3 in slow areas (floor: 2); it held the last one rather than spend it on a marginal alert. It flagged 9 calls for review and escalated 3 calls at exactly 15 minutes, among them one PITT had scored low (39.5%); that patient waited 20.6 minutes. 36 briefings, 125 tool calls. Saved in `outputs/shift_runs/`. One shift shows behaviour, not a measured improvement.

## Setup and usage

1. Python 3.13: `pip install -r requirements.txt`. Put a Claude API key in `.env` (copy `.env.example`).
2. `python tests/test_shift_offline.py` and `python tests/test_offline.py`: checks without a key.
3. `streamlit run app.py`: four pages. **Overview** (the project for SFFD leadership), **Shift agent** (a live feed: the 2026 calls arrive on a running clock and the agent decides each one as it comes, either replaying a saved run or with Claude deciding now; or step from event to event and approve each request yourself), **Single-call assistant** (the 12 test calls) and **Live CAD feed** (the simulator and the agent, live) and **Results** (the table above). Saved runs and answers in `outputs/` work without a key.
4. Live CAD feed in two terminals: `python cad_simulator.py --generate --busy 1.5` and `python cad_feed.py [--claude]`; or the **Live CAD feed** page, which can start both.
5. `python evaluate_shift.py [--agent --shifts N]`: the table above; with `--agent`, also runs the agent and saves each run.

## Limitations

- **Replay, not live:** a deployment would read from the dispatch system. The agent's decisions do not change the replayed history, so the results show which calls it would flag, not that backup shortens waits.
- **Small, single-season test:** winter 2026 only (the Giants home-game feature is 0 for all of it).
- **Floor size and the 15-minute overdue mark are assumptions** for the city to set. REVIEW and OVERDUE say what to look at, not which unit to send.
