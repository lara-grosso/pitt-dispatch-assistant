"""Run the assistant on the 12 sample calls and check every answer.

    python evaluate.py

Writes two files to outputs/:
  evaluation_results.csv       one row per call, with automatic checks and blank columns
                               for a person on the team to rate the answer
  evaluation_transcripts.md    the full answer and tool calls for each call

The automatic checks catch mechanical failures. Whether an answer is actually useful to
a dispatcher is for a person to judge.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

from pitt_agent import expected_recommendation, make_client, parse_policy, run_assistant
from pitt_tools import get_area_history, get_risk_score, load_sample_calls

OUTPUTS = Path(__file__).parent / "outputs"
WORD_LIMIT = 120
ALWAYS_ALLOWED = {0, 1, 2, 3, 10, 20, 911}   # small counts, priority 3, the 10-minute standard, the 20% budget, 911


def numbers_in(text):
    return [float(n.replace(",", "")) for n in re.findall(r"(?<![\w.])\d[\d,]*\.?\d*", str(text))]


def unsupported_numbers(answer, result):
    """Numbers in the answer that appear nowhere in the call record or the tool results."""
    sources = json.dumps(result["facts"]) + json.dumps([step["output"] for step in result["trace"]])
    # every number in the sources counts, including years inside field names such as "..._of_2025_calls"
    allowed = {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", sources)}
    allowed |= {float(n) for n in ALWAYS_ALLOWED}
    hour = result["facts"].get("hour")
    if hour is not None:
        allowed.add(float(int(hour) % 12 or 12))   # "6 pm" for hour 18
    body = re.sub(r"^\s*-\s", "", answer, flags=re.MULTILINE)
    return sorted({n for n in numbers_in(body) if not any(abs(n - a) <= 0.5 for a in allowed)})


def check(result):
    """Automatic checks on one answer."""
    call = result["call_number"]
    truth = get_risk_score(call)
    facts = result["facts"]
    slow_area = bool(get_area_history(facts["neighborhood"], facts["hour"]).get("slow_area", False))
    expected = expected_recommendation(truth["alert"], slow_area)
    tools_used = [step["tool"] for step in result["trace"]]
    answer = result["answer"]
    risk_line = re.search(r"RISK:\s*\**\s*([\d.]+)\s*%", answer)
    quoted = float(risk_line.group(1)) if risk_line else None
    extra = unsupported_numbers(answer, result)
    retrieved = {p["document"].lower() for step in result["trace"] if step["tool"] == "search_guidance"
                 for p in step["output"].get("passages", [])}
    policy = (parse_policy(answer) or "").lower()
    checks = {
        "finished": result["finished"],
        "used_risk_tool": "get_risk_score" in tools_used,
        "used_history_tool": "get_area_history" in tools_used,
        "used_guidance_tool": "search_guidance" in tools_used,
        "format_ok": result["recommendation"] is not None and risk_line is not None,
        "recommendation_matches_rule": result["recommendation"] == expected,
        "risk_quoted_correctly": quoted is not None and abs(quoted - truth["risk_score_percent"]) <= 0.5,
        "within_word_limit": len(answer.split()) <= WORD_LIMIT,
        "no_unsupported_numbers": len(extra) == 0,
        "cites_retrieved_document": any(title in policy for title in retrieved),
    }
    return {
        "call_number": call,
        "risk_score_percent": truth["risk_score_percent"],
        "alert": truth["alert"],
        "slow_area": slow_area,
        "expected": expected,
        "recommended": result["recommendation"],
        **checks,
        "unsupported_numbers": ", ".join(f"{n:g}" for n in extra),
        "words": len(answer.split()),
        "tool_calls": len(tools_used),
        "all_checks_pass": all(checks.values()),
    }


def evaluate(client=None, model=None, calls=None, verbose=True, out_dir=OUTPUTS):
    """Run the agent on the sample calls and save the results to out_dir (the tests pass a temporary folder)."""
    sample = load_sample_calls()
    calls = list(calls or sample.index)
    rows, transcripts = [], ["# PITT dispatch assistant: evaluation transcripts\n"]
    for call in calls:
        if verbose:
            print(f"Call {call} ...")
        try:
            result = run_assistant(call, client=client, model=model)
        except Exception as exc:  # one failed call must not stop the whole run
            result = {"call_number": str(call), "facts": {"neighborhood": sample.loc[call, "neighborhood"],
                      "hour": int(sample.loc[call, "hour"])}, "answer": f"ERROR: {exc}", "recommendation": None,
                      "trace": [], "finished": False, "model": model}
        row = check(result)
        row["why_chosen"] = sample.loc[call, "why_chosen"]
        row["actual_late"] = int(sample.loc[call, "actual_late"])
        row["actual_wait_min"] = float(sample.loc[call, "actual_wait_min"])
        row["answer"] = result["answer"]
        row["human_rating_1_to_5"] = ""
        row["human_notes"] = ""
        rows.append(row)

        transcripts.append(f"## Call {call}: {row['why_chosen']}\n")
        transcripts.append("**Call record**\n\n```json\n" + json.dumps(result["facts"], indent=1) + "\n```\n")
        for step in result["trace"]:
            transcripts.append(f"**Tool** `{step['tool']}` input `{json.dumps(step['input'])}`\n\n"
                               f"```json\n{json.dumps(step['output'], indent=1)}\n```\n")
        transcripts.append("**Assistant answer**\n\n```\n" + result["answer"] + "\n```\n")
        transcripts.append(f"**Checks:** expected {row['expected']}, recommended {row['recommended']}, "
                           f"all automatic checks pass: {row['all_checks_pass']}. "
                           f"What happened: patient waited {row['actual_wait_min']} minutes.\n")

    results = pd.DataFrame(rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(exist_ok=True)
    results.to_csv(out_dir / "evaluation_results.csv", index=False)
    (out_dir / "evaluation_transcripts.md").write_text("\n".join(transcripts), encoding="utf-8")
    return results


def summary(results):
    check_columns = ["finished", "used_risk_tool", "used_history_tool", "used_guidance_tool", "format_ok",
                     "recommendation_matches_rule", "risk_quoted_correctly", "within_word_limit",
                     "no_unsupported_numbers", "cites_retrieved_document", "all_checks_pass"]
    table = pd.DataFrame({"Check": check_columns,
                          "Passed": [int(results[c].sum()) for c in check_columns],
                          "Of": len(results)})
    return table


if __name__ == "__main__":
    results = evaluate(client=make_client())
    print()
    print(summary(results).to_string(index=False))
    print(f"\nSaved to {OUTPUTS / 'evaluation_results.csv'} and {OUTPUTS / 'evaluation_transcripts.md'}")
    sys.exit(0)
