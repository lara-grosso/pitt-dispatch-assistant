"""Shared data for the app pages. Every number shown comes from the saved outputs."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
REPO_URL = "https://github.com/msun-25/AI-Edge-Project"
DEMO_RUN = ROOT / "outputs" / "shift_runs" / "2026-02-13_1600.json"


def footer():
    st.divider()
    st.caption(f"Code, tests and saved runs: [{REPO_URL.removeprefix('https://')}]({REPO_URL}) · "
               "15.071 The AI Edge, MIT Sloan, Fall 2026 · A decision aid: a dispatcher makes every decision.")


@st.cache_data
def policy_results():
    return pd.read_csv(ROOT / "outputs" / "shift_policy_results.csv")


@st.cache_data
def demo_run():
    return json.loads(DEMO_RUN.read_text()) if DEMO_RUN.exists() else None
