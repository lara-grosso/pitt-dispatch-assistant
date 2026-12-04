"""The PITT web app: an overview, the shift agent, the single-call assistant and the results.

    streamlit run app.py

Every page works without an API key from saved runs; the live modes need ANTHROPIC_API_KEY
in .env (or in Streamlit Community Cloud's Secrets).
"""
import os

import streamlit as st

# On Streamlit Community Cloud the key is a Secret in the app's dashboard, never in the repo.
# Locally there is no secrets.toml, so st.secrets raises and the pages fall back to .env.
try:
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ.setdefault("ANTHROPIC_API_KEY", st.secrets["ANTHROPIC_API_KEY"])
except Exception:
    pass

pages = [
    st.Page("pages/0_Overview.py", title="Overview", icon="🏠", default=True),
    st.Page("pages/2_Shift_replay.py", title="Shift agent", icon="🚑", url_path="Shift_replay"),
    st.Page("pages/4_CAD_feed.py", title="Live CAD feed", icon="📡", url_path="CAD_feed"),
    st.Page("pages/1_Single_call.py", title="Single-call assistant", icon="📞", url_path="Single_call"),
    st.Page("pages/3_Results.py", title="Results", icon="📊", url_path="Results"),
]
st.navigation(pages).run()
