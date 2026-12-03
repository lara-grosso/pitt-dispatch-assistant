"""The three tools the PITT dispatch assistant can call.

1. get_risk_score(call_number)        runs the trained PITT model on one call
2. get_area_history(neighborhood, hour)  late rates for that place and time, 2022-2024
3. search_guidance(query)             finds passages in the reference documents

Each tool returns a plain dictionary so the result can be sent to the language model as JSON.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

HERE = Path(__file__).parent
ASSETS = HERE / "assets"
KNOWLEDGE = HERE / "knowledge"

TEXT_COLUMNS = ["call_number", "original_priority", "neighborhood", "zipcode",
                "station_area", "battalion", "supervisor_district"]
CATEGORIES = ["original_priority", "neighborhood", "zipcode", "station_area",
              "battalion", "supervisor_district", "hour", "day_of_week", "month"]
NUMBERS = ["latitude", "longitude", "is_weekend", "calls_last_hour", "ambulances_busy",
           "is_holiday", "km_to_nearest_station", "rain_mm", "temperature_c", "wind_kmh",
           "is_raining", "giants_home_game"]
INPUTS = CATEGORIES + NUMBERS
SMALL_SAMPLE = 300   # fewer calls than this and a neighbourhood rate is flagged as unreliable
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---------- loading (done once, then reused) ----------

@lru_cache(maxsize=1)
def _model():
    return joblib.load(ASSETS / "pitt_model.joblib")


@lru_cache(maxsize=1)
def _reference():
    return json.loads((ASSETS / "score_reference.json").read_text())


@lru_cache(maxsize=1)
def _area_history():
    return pd.read_csv(ASSETS / "area_history.csv")


@lru_cache(maxsize=1)
def load_sample_calls():
    """The 12 real 2026 calls used for the demo and the evaluation."""
    df = pd.read_csv(ASSETS / "sample_calls.csv", dtype={c: "string" for c in TEXT_COLUMNS})
    return df.set_index("call_number")


def _priority_note(initial):
    """Explain the initial priority in words, so it is not misread."""
    if initial == "3":
        return "Rated priority 3 (emergency) from the start."
    if initial in {"1", "2"}:
        return (f"First rated priority {initial} (less urgent), then upgraded to priority 3. "
                "Upgraded calls are a known delay factor.")
    return f"Initial code '{initial}' is a dispatch code the team did not interpret. The final priority is 3."


def call_facts(call_number):
    """What the dispatcher's screen would show for a call. The outcome is never included."""
    row = load_sample_calls().loc[str(call_number)]
    initial = str(row["original_priority"])
    return {
        "call_number": str(call_number),
        "received": str(row["received"]),
        "final_priority": "3 (emergency)",
        "initial_priority": initial,
        "initial_priority_note": _priority_note(initial),
        "neighborhood": str(row["neighborhood"]),
        "zipcode": str(row["zipcode"]),
        "hour": int(row["hour"]),
        "day_of_week": DAYS[int(row["day_of_week"])],
        "calls_in_last_hour": int(row["calls_last_hour"]),
        "ambulances_busy": int(row["ambulances_busy"]),
        "km_to_nearest_station": round(float(row["km_to_nearest_station"]), 2),
        "is_raining": bool(row["is_raining"]),
        "is_holiday": bool(row["is_holiday"]),
        "giants_home_game": bool(row["giants_home_game"]),
    }


# ---------- tool 1: risk score ----------

def get_risk_score(call_number):
    """Score one call with the trained PITT model."""
    calls = load_sample_calls()
    call_number = str(call_number).strip()
    if call_number not in calls.index:
        return {"error": f"Call {call_number} was not found."}
    row = calls.loc[[call_number], INPUTS].copy()
    for c in CATEGORIES:
        row[c] = row[c].astype(str)
    score = float(_model().predict_proba(row)[:, 1][0])
    ref = _reference()
    cutoff = ref["alert_cutoff"]
    percentile = int(np.searchsorted(ref["validation_score_percentiles"], score, side="right") - 1)
    percentile = max(0, min(100, percentile))
    return {
        "call_number": call_number,
        "risk_score_percent": round(score * 100, 1),
        "alert_cutoff_percent": round(cutoff * 100, 1),
        "alert": bool(score >= cutoff),
        "riskier_than_percent_of_2025_calls": percentile,
        "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives "
                   "more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls.",
    }


# ---------- tool 2: area history ----------

def get_area_history(neighborhood, hour):
    """Late rates for a neighbourhood and hour, from 2022-2024 training calls."""
    table = _area_history()
    ref = _reference()
    try:
        hour = int(hour)
    except (TypeError, ValueError):
        return {"error": "hour must be a whole number from 0 to 23."}
    hood = table[table["neighborhood"].str.lower() == str(neighborhood).strip().lower()]
    if hood.empty:
        return {"error": f"No history for neighbourhood '{neighborhood}'.",
                "citywide_late_percent": round(ref["citywide_late_rate_2022_2024"] * 100)}
    first = hood.iloc[0]
    result = {
        "neighborhood": str(first["neighborhood"]),
        "neighborhood_late_percent": round(float(first["hood_late_rate"]) * 100),
        "neighborhood_calls_2022_2024": int(first["hood_calls"]),
        "citywide_late_percent": round(ref["citywide_late_rate_2022_2024"] * 100),
        "slow_area": bool(first["slow_area"]),
        "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
    }
    if int(first["hood_calls"]) < SMALL_SAMPLE:
        result["small_sample_warning"] = (f"Only {int(first['hood_calls'])} calls in this neighbourhood in 2022-2024. "
                                          "Its late rates are unreliable.")
    at_hour = hood[hood["hour"] == hour]
    if at_hour.empty:
        result["hour"] = hour
        result["note"] = "No calls at this hour in 2022-2024; use the neighbourhood rate."
    else:
        r = at_hour.iloc[0]
        result.update({
            "hour": hour,
            "late_percent_at_this_hour": round(float(r["late_rate"]) * 100),
            "calls_at_this_hour_2022_2024": int(r["calls"]),
            "simple_rule_would_alert": bool(float(r["rule_rate"]) >= ref["rule_cutoff"]),
        })
    return result


# ---------- tool 3: document retrieval ----------

@lru_cache(maxsize=1)
def _passages():
    """Split every reference document into passages, one per '## ' section."""
    passages = []
    for path in sorted(KNOWLEDGE.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        for block in re.split(r"\n## ", text)[1:]:
            heading, _, body = block.partition("\n")
            passages.append({"document": title, "section": heading.strip(), "text": body.strip()})
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([f"{p['document']} {p['section']} {p['text']}" for p in passages])
    return passages, vectorizer, matrix


def search_guidance(query, top_k=2):
    """Return the passages of the reference documents that best match the query."""
    passages, vectorizer, matrix = _passages()
    scores = cosine_similarity(vectorizer.transform([str(query)]), matrix)[0]
    best = np.argsort(-scores)[:top_k]
    found = [{"document": passages[i]["document"], "section": passages[i]["section"],
              "text": passages[i]["text"]} for i in best if scores[i] > 0]
    if not found:
        return {"query": query, "passages": [], "note": "Nothing relevant was found in the reference documents."}
    return {"query": query, "passages": found}


# ---------- what the language model is told about the tools ----------

TOOL_DEFINITIONS = [
    {
        "name": "get_risk_score",
        "description": "Run the PITT model on one emergency call. Returns the risk score in percent, "
                       "the alert cut-off, and whether the call gets an alert. Always call this first.",
        "input_schema": {
            "type": "object",
            "properties": {"call_number": {"type": "string", "description": "The call number, e.g. 260010043"}},
            "required": ["call_number"],
        },
    },
    {
        "name": "get_area_history",
        "description": "Look up how often ambulances were late for this neighbourhood and hour in 2022-2024, "
                       "whether the neighbourhood is a slow area, and what a simple neighbourhood-and-time rule would do.",
        "input_schema": {
            "type": "object",
            "properties": {
                "neighborhood": {"type": "string", "description": "Neighbourhood name exactly as in the call record"},
                "hour": {"type": "integer", "description": "Hour of day the call was received, 0 to 23"},
            },
            "required": ["neighborhood", "hour"],
        },
    },
    {
        "name": "search_guidance",
        "description": "Search the reference documents: the city response standard, the PITT model card, "
                       "the alert policy, the equity floor for slow areas, and known delay factors. "
                       "Call this once for every call, to find the policy behind your recommendation.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "What to look for, in plain words"}},
            "required": ["query"],
        },
    },
]

TOOL_FUNCTIONS = {
    "get_risk_score": get_risk_score,
    "get_area_history": get_area_history,
    "search_guidance": search_guidance,
}


def run_tool(name, arguments):
    """Run a tool by name. Errors are returned as data so the agent can recover."""
    if name not in TOOL_FUNCTIONS:
        return {"error": f"Unknown tool '{name}'."}
    try:
        return TOOL_FUNCTIONS[name](**arguments)
    except TypeError as exc:
        return {"error": f"Wrong arguments for {name}: {exc}"}
