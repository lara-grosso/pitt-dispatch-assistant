"""The PITT web app: a real shift played live with the agent deciding, and the results.

    streamlit run app.py

Both pages work without an API key, from the saved run and results in outputs/.
"""
import streamlit as st

pages = [
    st.Page("pages/1_Live.py", title="Live shift", icon="🚑", default=True),
    st.Page("pages/2_Results.py", title="Results", icon="📊", url_path="Results"),
]
st.navigation(pages).run()
