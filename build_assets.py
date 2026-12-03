"""Build the small files the assistant needs from the Project 1 repository.

Run once from the project2 folder:

    python build_assets.py "../EMS Final 2"

It copies the trained PITT model and writes three small tables to assets/:
  area_history.csv      late rate by neighbourhood and hour, 2022-2024 training calls
  score_reference.json  alert cut-offs and the spread of 2025 risk scores
  sample_calls.csv      12 real 2026 test calls used for the demo and the evaluation

Nothing in the Project 1 folder is changed.
"""
import json
import shutil
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

SEED = 1234
LABEL = "late_call_to_arrival"
ALERT_SHARE = 0.20
TEXT_COLUMNS = ["call_number", "original_priority", "neighborhood", "zipcode",
                "station_area", "battalion", "supervisor_district"]
CATEGORIES = ["original_priority", "neighborhood", "zipcode", "station_area",
              "battalion", "supervisor_district", "hour", "day_of_week", "month"]
NUMBERS = ["latitude", "longitude", "is_weekend", "calls_last_hour", "ambulances_busy",
           "is_holiday", "km_to_nearest_station", "rain_mm", "temperature_c", "wind_kmh",
           "is_raining", "giants_home_game"]
INPUTS = CATEGORIES + NUMBERS
SLOW_AREA_RATE = 0.50      # "slow area" = half or more of 2022-24 calls late (Project 1 definition)
SLOW_AREA_MIN_CALLS = 300  # same minimum as the Project 1 maps


def load(repo, split):
    path = repo / "data" / "processed" / f"{split}.csv.gz"
    df = pd.read_csv(path, dtype={c: "string" for c in TEXT_COLUMNS}).set_index("call_number")
    for c in CATEGORIES:
        df[c] = df[c].astype(str)
    return df


def lookup_table(history, smoothing=50):
    """The Project 1 benchmark: smoothed late rate by neighbourhood and hour."""
    hood = history.groupby("neighborhood")[LABEL].agg(hood_late_rate="mean", hood_calls="count")
    table = history.groupby(["neighborhood", "hour"])[LABEL].agg(late="sum", calls="count").reset_index()
    table = table.merge(hood, on="neighborhood")
    table["rule_rate"] = (table["late"] + smoothing * table["hood_late_rate"]) / (table["calls"] + smoothing)
    table["late_rate"] = table["late"] / table["calls"]
    return table, hood


def main(repo_dir):
    repo = Path(repo_dir)
    assets = Path(__file__).parent / "assets"
    assets.mkdir(exist_ok=True)

    shutil.copy(repo / "outputs" / "pitt_model.joblib", assets / "pitt_model.joblib")
    model = joblib.load(assets / "pitt_model.joblib")

    train, validation, test = load(repo, "train"), load(repo, "validation"), load(repo, "test")

    # 1. Area history, from training calls only
    table, hood = lookup_table(train)
    table["slow_area"] = ((table["hood_late_rate"] >= SLOW_AREA_RATE)
                          & (table["hood_calls"] >= SLOW_AREA_MIN_CALLS)).astype(int)
    table[["neighborhood", "hour", "calls", "late_rate", "rule_rate", "hood_late_rate",
           "hood_calls", "slow_area"]].round(4).to_csv(assets / "area_history.csv", index=False)

    # 2. Cut-offs, both frozen on 2025 validation calls exactly as in Project 1
    val_scores = model.predict_proba(validation[INPUTS])[:, 1]
    rule_val = validation[["neighborhood", "hour"]].merge(
        table[["neighborhood", "hour", "rule_rate"]], on=["neighborhood", "hour"], how="left")["rule_rate"]
    rule_val = rule_val.fillna(train[LABEL].mean()).to_numpy()
    reference = {
        "alert_cutoff": float(np.quantile(val_scores, 1 - ALERT_SHARE)),
        "rule_cutoff": float(np.quantile(rule_val, 1 - ALERT_SHARE)),
        "citywide_late_rate_2022_2024": float(train[LABEL].mean()),
        "validation_score_percentiles": [float(q) for q in np.quantile(val_scores, np.linspace(0, 1, 101))],
    }
    (assets / "score_reference.json").write_text(json.dumps(reference, indent=1))

    # 3. Sample calls: real 2026 test calls chosen to cover different situations
    test = test.copy()
    test["risk_score"] = model.predict_proba(test[INPUTS])[:, 1]
    test["alert"] = (test["risk_score"] >= reference["alert_cutoff"]).astype(int)
    slow = set(table.loc[table["slow_area"] == 1, "neighborhood"])
    test["slow_area"] = test["neighborhood"].isin(slow).astype(int)
    cut = reference["alert_cutoff"]
    rng = np.random.default_rng(SEED)

    def pick(mask, n, why):
        pool = test[mask & ~test.index.isin(chosen)]
        ids = rng.choice(pool.index.to_numpy(), size=min(n, len(pool)), replace=False)
        for i in ids:
            chosen.append(i)
            reasons.append(why)

    chosen, reasons = [], []
    pick((test.risk_score >= 0.70) & (test[LABEL] == 1), 2, "High risk, patient was late")
    pick((test.risk_score >= 0.60) & (test[LABEL] == 0), 2, "High risk, patient was on time (false alarm)")
    pick((test.risk_score.between(cut, cut + 0.02)), 1, "Just above the alert cut-off")
    pick((test.risk_score.between(cut - 0.02, cut)) & (test.slow_area == 0), 1, "Just below the alert cut-off")
    pick((test.alert == 0) & (test.slow_area == 1) & (test[LABEL] == 1), 2, "No alert, slow area, patient was late")
    pick((test.alert == 0) & (test.slow_area == 1) & (test[LABEL] == 0), 1, "No alert, slow area, patient was on time")
    pick((test.risk_score <= 0.20) & (test.slow_area == 0) & (test[LABEL] == 0), 2, "Low risk, patient was on time")
    pick((test.alert == 0) & (test.slow_area == 0) & (test[LABEL] == 1), 1, "Low risk, patient was late (missed)")

    sample = test.loc[chosen, INPUTS + ["received", LABEL, "call_to_arrival_min"]].copy()
    sample.insert(0, "why_chosen", reasons)
    sample = sample.rename(columns={LABEL: "actual_late", "call_to_arrival_min": "actual_wait_min"})
    sample["actual_wait_min"] = sample["actual_wait_min"].round(1)
    sample.to_csv(assets / "sample_calls.csv")

    print(f"Alert cut-off: {reference['alert_cutoff']:.4f}   rule cut-off: {reference['rule_cutoff']:.4f}")
    print(f"Slow areas: {sorted(slow)}")
    print(f"Sample calls written: {len(sample)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../EMS Final 2")
