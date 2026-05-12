"""
MinnalFlow: AI-Powered Grid Management for Kerala
Main entry point — multi-page Streamlit application.
"""
import streamlit as st
import os
import sys

# Add root to path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Page Config — must be the very first Streamlit call
st.set_page_config(
    page_title="MinnalFlow: AI Grid Management",
    layout="wide",
    page_icon="⚡",
    initial_sidebar_state="expanded"
)

from src.shared_ui import render_sidebar

# ─── Render shared sidebar & get context ───
lang, t, district, df = render_sidebar()

if df is None:
    st.error("Data not found. Please run the data pipeline first (`python src/data_collection.py` → `python src/feature_engineering.py` → `python src/train_model.py`).")
    st.stop()

# ─── Page Router ───
page = st.session_state.get("current_page", "🏠 Dashboard")

if page == "🏠 Dashboard":
    from src.pages.dashboard import render
    render(lang, t, district, df)
elif page == "🗺️ Risk Map":
    from src.pages.risk_map import render
    render(lang, t, district, df)
elif page == "⏰ Smart Scheduler":
    from src.pages.smart_scheduler import render
    render(lang, t, district, df)
elif page == "📊 Accuracy Tracker":
    from src.pages.accuracy_tracker import render
    render(lang, t, district, df)
elif page == "🌧️ Monsoon Mode":
    from src.pages.monsoon_mode import render
    render(lang, t, district, df)
elif page == "💾 My Profile":
    from src.pages.my_profile import render
    render(lang, t, district, df)
elif page == "📄 PDF Reports":
    from src.pages.pdf_reports import render
    render(lang, t, district, df)
elif page == "📰 Live Outages":
    from src.pages.live_outages import render
    render(lang, t, district, df)
