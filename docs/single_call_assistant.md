# Single-call assistant (version 1 and 2 details)

This was the project README before the shift agent was added. The one-page summary is in ../README.md.

15.071 The AI Edge (MIT Sloan), Fall 2026 · Project 2 · Team: Amy, Koushik, Lara, Rakesh, Suraj

An AI agent that turns a PITT risk score into a short, explained recommendation for a San Francisco Fire Department dispatcher. It builds on Project 1 (PITT, the Patients In Time Tool).

## Problem

Project 1 produced a model that flags the emergency medical calls most likely to wait more than 10 minutes for an ambulance. A bare score does not tell a dispatcher why a call is flagged, what the policy says to do, or how to treat calls from slow areas that fall below the cut-off. The assistant answers those questions for each call, in under 120 words.

## How it works

```
call record ──> language model (Claude) ──> recommendation for the dispatcher
                     │   ▲
          tool calls │   │ tool results
                     ▼   │
   1. get_risk_score      runs the trained PITT model on the call
   2. get_area_history    late rates for the neighbourhood and hour, 2022-2024
   3. search_guidance     retrieves passages from five reference documents
```

1. The agent receives the call record a dispatcher would see: location, time, priority, system load and weather. The outcome is never included.
2. The language model decides which tools to call and reads the results. It may take up to six steps.
3. It applies a fixed decision rule and writes the answer in a fixed format.

| Situation | Recommendation |
|---|---|
| PITT alert (risk score at or above the frozen cut-off, the riskiest 20% of calls) | BACKUP |
| No alert, and the neighbourhood is a slow area (half or more of 2022-2024 calls late) | REVIEW |
| Otherwise | STANDARD |

The REVIEW outcome implements the equity floor proposed in Project 1: calls from slow areas are not treated as low risk only because they fall below the cut-off.

**Design choices**

- **Model:** Claude Sonnet 5.5 through the Claude API (`claude-sonnet-5-5`). Set `PITT_LLM_MODEL` to use another model.
- **Tools, not free text, for numbers:** the risk score always comes from the PITT model. The prompt forbids the language model from estimating it.
- **Retrieval:** the five documents in `knowledge/` are split into passages and matched to the query with TF-IDF. The documents restate the Project 1 deck and README, with the source noted in each.
- **Prompt:** in `pitt_agent.py` (`SYSTEM_PROMPT`). It sets the order of tool calls, the decision rule, the output format and the word limit.

## Files

| File | Purpose |
|---|---|
| `demo.ipynb` | Walk-through: the tools, one call end to end, then the evaluation |
| `pitt_agent.py` | The agent loop and the prompt |
| `pitt_tools.py` | The three tools |
| `evaluate.py` | Runs the 12 sample calls and checks every answer |
| `tests/test_offline.py` | Checks that run without an API key |
| `knowledge/` | Five reference documents used for retrieval |
| `assets/` | Trained PITT model, area history table, score cut-offs, 12 sample calls |
| `build_assets.py` | Rebuilds `assets/` from the Project 1 repository |

## Setup

1. Python 3.13. Create a virtual environment and run `pip install -r requirements.txt`.
2. Get a Claude API key from the Claude Console (platform.claude.com).
3. Copy `.env.example` to `.env` and paste the key after `ANTHROPIC_API_KEY=`. The notebook can also do this for you. The key is never committed.
4. Optional: `python build_assets.py "<path to the Project 1 repository>"` rebuilds `assets/`. The built files are already included.

## Usage

- **Check the installation, no key needed:** `python tests/test_offline.py`
- **Demo:** open `demo.ipynb` and choose Run All.
- **Evaluation from the command line:** `python evaluate.py`
- **One call in Python:**

```python
from pitt_agent import run_assistant
result = run_assistant("262923405", verbose=True)
print(result["answer"])
```

## Evaluation

`evaluate.py` runs the assistant on 12 real calls from the 2026 test set, chosen to cover clear alerts, false alarms, scores just above and below the cut-off, slow-area calls without an alert, and low-risk calls. For each answer it checks automatically whether the assistant:

- called all three tools
- cited a reference document it actually retrieved
- followed the output format
- gave the recommendation the decision rule requires
- quoted the risk score correctly
- stayed within the word limit
- used only numbers found in the call record or the tool results

Results are saved to `outputs/evaluation_results.csv`, with two blank columns for a person to rate each answer, and to `outputs/evaluation_transcripts.md`, which shows every tool call and answer. The offline test confirms that these checks pass for a rule-following stand-in and fail for one that breaks the rules.

### Version 1 results and what we changed

The first run (its files are in the git history, commit 6c4c57f) gave the recommendation the rule requires on 12 of 12 calls, quoted the risk score correctly on 12 of 12, and stayed within the word limit on 12 of 12. Reading the answers showed four problems:

| Problem found in version 1 | Change in version 2 |
|---|---|
| The assistant searched the reference documents on only 1 of 12 calls, because the prompt made it optional | Retrieval is required, and the answer has a POLICY line naming the document used |
| On an upgraded call it read "initial priority 2" as a reason to doubt the score, when upgraded calls are a known delay factor | The call record now explains the initial priority in words |
| On low-risk calls it suggested watching the call because of busy ambulances or rain, without support | The prompt forbids presenting a fact as a risk factor without support from a tool or document |
| It quoted a 65% late rate for a neighbourhood with only 69 past calls | The history tool flags small samples and the prompt says not to use them |

The number check in version 1 also wrongly flagged correct figures, such as the year in "riskier than 98% of 2025 calls". That was a fault in the checker and is fixed.

One failure cannot be fixed in the assistant: it inherits PITT's misses. A call scored at 14% risk received STANDARD, and that patient waited 51 minutes.

### Version 2 results

After the four fixes above, all 12 of 12 calls pass every automated check: all three tools used, the required output format, the recommendation the decision rule requires, the risk score quoted correctly, the word limit respected, no unsupported numbers, and a POLICY line citing a document the assistant actually retrieved. The two calls affected by the version 1 problems (an upgraded-priority call, and a call in a 69-call neighbourhood) now read correctly: the upgrade is explained rather than treated as a doubt, and the small sample is named and left out of the reasoning.


## Limitations

- **Risk, not cause.** PITT predicts which calls are likely to be late. Neither PITT nor the assistant shows that sending backup shortens the wait.
- **Small evaluation.** Twelve calls show how the assistant behaves. They do not measure how often it is right.
- **Automatic checks are mechanical.** They catch a wrong label or an invented number. They do not judge whether the reasons are the most useful ones.
- **The slow-area floor is a proposal.** Its size has not been set, so REVIEW flags the call without saying what the dispatcher should do.
- **Prototype only.** Calls come from a file of past calls. A live system would need a connection to the dispatch software, a response-time budget and human oversight.
- **Reference documents are short.** They cover the team's Project 1 findings, not the department's full protocols.
