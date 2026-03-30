"""
app.py
------
Main entry point for the Performance Tracker Streamlit app.
Run with: streamlit run app.py
"""

import streamlit as st
import sys
from pathlib import Path

# Make sure sub-packages are importable
sys.path.insert(0, str(Path(__file__).parent))

from database.db import init_db

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Performance Tracker",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Init DB on cold start ─────────────────────────────────────────────────────
init_db()

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0F0F1A 0%, #1A1A2E 100%);
    border-right: 1px solid rgba(124, 58, 237, 0.2);
}
section[data-testid="stSidebar"] .st-emotion-cache-1cypcdb { background: transparent; }

/* Metric cards */
[data-testid="stMetricValue"] {
    font-size: 1.8rem !important;
    font-weight: 700 !important;
    color: #7C3AED !important;
}
[data-testid="stMetricDelta"] { font-size: 0.82rem !important; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #7C3AED, #06B6D4);
    color: white;
    border: none !important;
    border-radius: 10px;
    font-weight: 600;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(124,58,237,0.5);
}
.stButton > button:active {
    transform: translateY(1px);
}


/* Cards */
.card {
    background: linear-gradient(135deg, rgba(26,26,46,0.95), rgba(22,33,62,0.9));
    border: 1px solid rgba(124, 58, 237, 0.2);
    border-radius: 16px;
    padding: 22px 24px;
    margin-bottom: 16px;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    transition: all 0.3s ease;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}
.card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 24px rgba(0, 0, 0, 0.3);
    border-color: rgba(124, 58, 237, 0.5);
}
.card-title {
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #64748B;
    margin-bottom: 6px;
}
.card-value {
    font-size: 2rem;
    font-weight: 700;
    color: #E2E8F0;
    line-height: 1.1;
}
.card-sub {
    font-size: 0.78rem;
    color: #64748B;
    margin-top: 4px;
}

/* Section headers */
.section-header {
    font-size: 1.35rem;
    font-weight: 700;
    color: #E2E8F0;
    padding-bottom: 6px;
    border-bottom: 2px solid rgba(124, 58, 237, 0.35);
    margin-bottom: 18px;
}

/* Insight pills */
.insight {
    background: rgba(124, 58, 237, 0.12);
    border-left: 3px solid #7C3AED;
    border-radius: 0 8px 8px 0;
    padding: 10px 14px;
    margin-bottom: 8px;
    font-size: 0.9rem;
    color: #CBD5E1;
}
.insight-warning { border-left-color: #F59E0B; background: rgba(245,158,11,0.08); }
.insight-success { border-left-color: #10B981; background: rgba(16,185,129,0.08); }
.insight-danger  { border-left-color: #EF4444; background: rgba(239,68,68,0.08); }

/* DataFrames */
.stDataFrame { border-radius: 10px; overflow: hidden; }

/* Progress bar */
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #7C3AED, #06B6D4);
    border-radius: 99px;
}

/* Tab strip */
.stTabs [role="tablist"] {
    gap: 4px;
    border-bottom: 1px solid rgba(124,58,237,0.2);
}
.stTabs [role="tab"] {
    border-radius: 8px 8px 0 0;
    padding: 6px 16px;
    font-weight: 500;
}
.stTabs [aria-selected="true"] {
    background: rgba(124,58,237,0.18) !important;
    color: #7C3AED !important;
    border-bottom: 2px solid #7C3AED;
}

/* Hide Streamlit branding */
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: rgba(15,15,26,0.95); }
</style>
""", unsafe_allow_html=True)


# ── Welcome banner (only on Home) ─────────────────────────────────────────────
st.markdown("""
<div style="
    background: linear-gradient(135deg, rgba(124,58,237,0.15), rgba(6,182,212,0.12));
    border: 1px solid rgba(124,58,237,0.3);
    border-radius: 18px;
    padding: 36px 40px;
    margin-bottom: 28px;
">
    <h1 style="font-size:2.2rem; font-weight:800; color:#E2E8F0; margin:0 0 8px 0;">
        ⚡ Performance Tracker
    </h1>
    <p style="color:#94A3B8; font-size:1rem; margin:0;">
        Your personal hub for skill development, trading mastery, and fitness excellence.
        Navigate using the sidebar to get started.
    </p>
</div>
""", unsafe_allow_html=True)


# ── Quick-nav cards ───────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
nav_items = [
    ("📅", "Daily Planner", "Plan your 7–11 PM schedule", "#7C3AED"),
    ("📊", "Data Analysis", "Track your learning journey", "#06B6D4"),
    ("📈", "Trading Journal", "Log & analyze XAUUSD trades", "#10B981"),
]
for col, (icon, title, desc, color) in zip([col1, col2, col3], nav_items):
    with col:
        st.markdown(f"""
        <div class="card" style="border-color: {color}33; text-align:center;">
            <div style="font-size:2rem;">{icon}</div>
            <div style="font-weight:700; color:#E2E8F0; margin:6px 0 4px;">{title}</div>
            <div style="font-size:0.82rem; color:#64748B;">{desc}</div>
        </div>""", unsafe_allow_html=True)

col4, col5, col6 = st.columns(3)
nav_items2 = [
    ("🏋️", "Fitness Tracker", "Log workouts and body metrics", "#F59E0B"),
    ("🏠", "Dashboard", "See all your KPIs at a glance", "#EF4444"),
    ("📋", "Reports", "Weekly & monthly insights", "#8B5CF6"),
]
for col, (icon, title, desc, color) in zip([col4, col5, col6], nav_items2):
    with col:
        st.markdown(f"""
        <div class="card" style="border-color: {color}33; text-align:center;">
            <div style="font-size:2rem;">{icon}</div>
            <div style="font-weight:700; color:#E2E8F0; margin:6px 0 4px;">{title}</div>
            <div style="font-size:0.82rem; color:#64748B;">{desc}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("""
<div style="text-align:center; color:#334155; margin-top:36px; font-size:0.78rem;">
    Use the sidebar ← to navigate between modules
</div>
""", unsafe_allow_html=True)
