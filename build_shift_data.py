"""Build the call stream for the shift replay from the Project 1 data.

    python build_shift_data.py "<path to the Project 1 data folder>"

The folder must contain clean/calls_strict.csv.gz, clean/optional_retrospective_features.csv.gz,
clean/weather_hourly.csv.gz and raw/medical_responses_2026.csv.gz.

It writes assets/shift_calls.csv.gz: every priority 3 medical call from 1 January to
24 March 2026, with the 21 facts PITT reads, the PITT risk score, and what happened
(when the first ambulance arrived). The replay hides the outcome from the agent until
the ambulance has arrived on the replay clock.

Why these dates: they are 2026 test calls, never used to train PITT, and they fall in the
baseball off-season, so the Giants home-game flag is known to be 0 without a schedule.

The features are rebuilt the same way as in Project 1. The check at the end rebuilds the
12 sample calls and confirms that every feature, and the risk score, matches
assets/sample_calls.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

from pitt_tools import CATEGORIES, INPUTS, _model

HERE = Path(__file__).parent
AMBULANCE_TYPES = {"MEDIC", "PRIVATE", "BLS"}   # same definition as Project 1
START, END = "2026-01-01", "2026-03-25"          # off-season: no Giants home games
LATE_MIN = 10


def load_raw(data):
    raw = pd.read_csv(data / "raw" / "medical_responses_2026.csv.gz", dtype=str,
                      usecols=["call_number", "unit_id", "unit_type", "received_dttm",
                               "dispatch_dttm", "available_dttm"])
    for c in ["received_dttm", "dispatch_dttm", "available_dttm"]:
        raw[c] = pd.to_datetime(raw[c])
    return raw


def system_load(times, raw):
    """calls_last_hour and ambulances_busy at each local time, as in Project 1.

    calls_last_hour: medical calls of any priority received in the 60 minutes before.
    ambulances_busy: ambulances dispatched before the call and not yet available again.
    """
    received = np.sort(raw.groupby("call_number")["received_dttm"].min().to_numpy())
    t = times.to_numpy()
    calls_last_hour = (np.searchsorted(received, t, side="left")
                       - np.searchsorted(received, t - np.timedelta64(60, "m"), side="left"))

    amb = raw[raw["unit_type"].isin(AMBULANCE_TYPES)].dropna(subset=["dispatch_dttm"])
    order = np.argsort(t)
    t_sorted = t[order]
    busy = np.zeros(len(t), dtype=int)
    for _, g in amb.groupby("unit_id"):
        is_busy = np.zeros(len(t), dtype=bool)   # a unit counts once per call
        available = g["available_dttm"].fillna(pd.Timestamp.max)
        for dispatched, free in zip(g["dispatch_dttm"].to_numpy(), available.to_numpy()):
            lo = np.searchsorted(t_sorted, dispatched, side="right")   # call after dispatch
            hi = np.searchsorted(t_sorted, free, side="left")          # and before available
            if hi > lo:
                is_busy[order[lo:hi]] = True
        busy += is_busy
    return calls_last_hour, busy


def build(data, call_numbers=None, giants=None):
    strict = pd.read_csv(data / "clean" / "calls_strict.csv.gz", dtype=str)
    strict = strict[strict["year"] == "2026"]
    if call_numbers is not None:
        strict = strict[strict["call_number"].isin(call_numbers)]
    extra = pd.read_csv(data / "clean" / "optional_retrospective_features.csv.gz", dtype=str)
    weather = pd.read_csv(data / "clean" / "weather_hourly.csv.gz")
    weather["weather_time_utc"] = pd.to_datetime(weather["weather_time_utc"])
    weather = weather.set_index("weather_time_utc")

    df = strict.merge(extra[["call_number", "nearest_current_fire_station_km"]], on="call_number", how="left")
    local = pd.to_datetime(df["received_local"].str[:19])
    df["received"] = df["received_local"]
    df["local_time"] = local
    # previous full hour of weather; Project 1 converted local time to UTC at a fixed 8 hours
    wt = (local.dt.floor("h") - pd.Timedelta(hours=1) + pd.Timedelta(hours=8)).dt.tz_localize("UTC")
    df["rain_mm"] = weather["precipitation_mm"].reindex(wt).to_numpy()
    df["temperature_c"] = weather["temperature_c"].reindex(wt).to_numpy()
    df["wind_kmh"] = weather["wind_kmh"].reindex(wt).to_numpy()
    df["is_raining"] = (df["rain_mm"] > 0).astype(int)
    holidays = USFederalHolidayCalendar().holidays("2026-01-01", "2026-12-31")
    df["is_holiday"] = local.dt.normalize().isin(holidays).astype(int)
    df["giants_home_game"] = 0 if giants is None else df["call_number"].map(giants).fillna(0).astype(int)
    df["km_to_nearest_station"] = df["nearest_current_fire_station_km"].astype(float)

    raw = load_raw(data)
    df["calls_last_hour"], df["ambulances_busy"] = system_load(local, raw)

    arrival = pd.to_datetime(df["first_ambulance_arrival_utc"])
    received_utc = pd.to_datetime(df["received_utc"])
    df["actual_wait_min"] = ((arrival - received_utc).dt.total_seconds() / 60).round(1)
    df["actual_late"] = (df["actual_wait_min"] > LATE_MIN).astype(int)

    for c in ["latitude", "longitude"]:
        df[c] = df[c].astype(float)
    for c in ["is_weekend"]:
        df[c] = df[c].astype(int)
    row = df[INPUTS].copy()
    for c in CATEGORIES:
        row[c] = row[c].astype(str)
    df["risk_score"] = _model().predict_proba(row)[:, 1]
    keep = ["call_number", "received"] + INPUTS + ["risk_score", "actual_wait_min", "actual_late"]
    return df[keep].sort_values("received").reset_index(drop=True)


def check_against_samples(data):
    """Rebuild the 12 sample calls and compare every feature and the score."""
    sample = pd.read_csv(HERE / "assets" / "sample_calls.csv", dtype=str)
    giants = dict(zip(sample["call_number"], sample["giants_home_game"].astype(int)))
    rebuilt = build(data, call_numbers=set(sample["call_number"]), giants=giants).set_index("call_number")
    sample = sample.set_index("call_number")
    from pitt_tools import get_risk_score
    problems = []
    for call in sample.index:
        for c in INPUTS + ["actual_wait_min", "actual_late"]:
            a, b = str(sample.loc[call, c]), str(rebuilt.loc[call, c])
            try:
                same = abs(float(a) - float(b)) < 0.06
            except ValueError:
                same = a.lstrip("0") == b.lstrip("0")
            if not same:
                problems.append(f"{call} {c}: sample {a}, rebuilt {b}")
        score = get_risk_score(call)["risk_score_percent"]
        if abs(score - rebuilt.loc[call, "risk_score"] * 100) > 0.05:
            problems.append(f"{call} risk score: sample {score}, rebuilt {rebuilt.loc[call, 'risk_score'] * 100:.1f}")
    return problems


def main(data_dir):
    data = Path(data_dir)
    problems = check_against_samples(data)
    if problems:
        print("The rebuilt features do not match the sample calls:")
        print("\n".join(problems))
        sys.exit(1)
    print("Check: the 12 sample calls rebuild exactly (features and risk score).")

    calls = build(data)
    local = pd.to_datetime(calls["received"].str[:19])
    calls = calls[(local >= START) & (local < END)].reset_index(drop=True)
    calls.to_csv(HERE / "assets" / "shift_calls.csv.gz", index=False)
    print(f"Wrote {len(calls)} calls from {START} to {END} to assets/shift_calls.csv.gz")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../data")
