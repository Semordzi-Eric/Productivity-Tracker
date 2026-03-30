"""
pages/1_Dashboard.py
--------------------
Main dashboard page: KPIs, streaks, insights, quick charts.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import init_db, get_tasks_by_date, get_all_tasks, get_all_study_sessions, get_all_trades, get_all_workouts
from utils.calculations import (
    weighted_productivity_score, compute_streak, win_rate,
    generate_insights, study_weekly_consistency
)
from utils.charts import bar_chart, donut_chart, gauge_chart, progress_value, equity_curve_chart

st.set_page_config(page_title="Dashboard — Performance Tracker", page_icon="🏠", layout="wide")
init_db()

# ── Shared CSS (imported via app.py but re-declared for direct page access) ───
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.card { background: linear-gradient(135deg, rgba(26,26,46,0.95), rgba(22,33,62,0.9));
    border: 1px solid rgba(124, 58, 237, 0.2); border-radius: 16px; padding: 22px 24px;
    margin-bottom: 16px; backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
    transition: all 0.3s ease; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1); }
.card:hover { transform: translateY(-4px); box-shadow: 0 12px 24px rgba(0, 0, 0, 0.3); border-color: rgba(124, 58, 237, 0.5); }
.card-title { font-size:0.78rem; font-weight:600; letter-spacing:0.08em;
    text-transform:uppercase; color:#64748B; margin-bottom:6px; }
.card-value { font-size:2rem; font-weight:700; color:#E2E8F0; }
.card-sub { font-size:0.78rem; color:#64748B; margin-top:4px; }
.section-header { font-size:1.25rem; font-weight:700; color:#E2E8F0;
    padding-bottom:6px; border-bottom:2px solid rgba(124,58,237,0.35); margin-bottom:18px; }
.insight { background:rgba(124,58,237,0.12); border-left:3px solid #7C3AED;
    border-radius:0 8px 8px 0; padding:10px 14px; margin-bottom:8px;
    font-size:0.9rem; color:#CBD5E1; }
.stProgress > div > div > div > div {
    background: linear-gradient(90deg, #7C3AED, #06B6D4); border-radius: 99px; }
[data-testid="stMetricValue"] { font-size:1.6rem !important; font-weight:700 !important; color:#7C3AED !important; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Page header ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">🏠 Dashboard</div>', unsafe_allow_html=True)

today = date.today()
week_start = today - timedelta(days=today.weekday())

# ── Load data ─────────────────────────────────────────────────────────────────
tasks_today  = get_tasks_by_date(today)
all_tasks    = get_all_tasks()
study_df     = get_all_study_sessions()
trades_df    = get_all_trades()
workouts_df  = get_all_workouts()

# ── Compute KPIs ──────────────────────────────────────────────────────────────
productivity = weighted_productivity_score(tasks_today)

# Study hours this week
study_week = pd.DataFrame()
if not study_df.empty:
    study_df["session_date"] = pd.to_datetime(study_df["session_date"])
    study_week = study_df[study_df["session_date"] >= pd.to_datetime(week_start)]
study_hours_week = round(study_week["duration"].sum() / 60, 1) if not study_week.empty else 0.0

# Trades this week
trades_week = pd.DataFrame()
if not trades_df.empty:
    trades_df["trade_date"] = pd.to_datetime(trades_df["trade_date"])
    trades_week = trades_df[trades_df["trade_date"] >= pd.to_datetime(week_start)]
wr = win_rate(trades_week) if not trades_week.empty else 0.0
weekly_pnl = round(trades_week["pnl"].sum(), 2) if not trades_week.empty else 0.0

# Workouts this week
workouts_week = pd.DataFrame()
if not workouts_df.empty:
    workouts_df["workout_date"] = pd.to_datetime(workouts_df["workout_date"])
    workouts_week = workouts_df[workouts_df["workout_date"] >= pd.to_datetime(week_start)]
workouts_count = len(workouts_week)

# Streaks
task_dates    = all_tasks["task_date"].tolist() if not all_tasks.empty else []
study_dates   = study_df["session_date"].astype(str).tolist() if not study_df.empty else []
workout_dates = workouts_df["workout_date"].astype(str).tolist() if not workouts_df.empty else []
task_streak    = compute_streak(task_dates)
study_streak   = compute_streak(study_dates)
workout_streak = compute_streak(workout_dates)

# ── Row 1 — TODAY'S SNAPSHOT ──────────────────────────────────────────────────
st.markdown("#### 📅 Today's Snapshot")
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""<div class="card">
        <div class="card-title">Today's Productivity</div>
        <div class="card-value">{productivity}%</div>
        <div class="card-sub">{int(tasks_today['completed'].sum()) if not tasks_today.empty else 0} / {len(tasks_today)} tasks done</div>
    </div>""", unsafe_allow_html=True)

with c2:
    st.markdown(f"""<div class="card">
        <div class="card-title">Study Hours (Week)</div>
        <div class="card-value">{study_hours_week}h</div>
        <div class="card-sub">Sessions logged this week</div>
    </div>""", unsafe_allow_html=True)

with c3:
    pnl_color = "#10B981" if weekly_pnl >= 0 else "#EF4444"
    pnl_sign  = "+" if weekly_pnl >= 0 else ""
    st.markdown(f"""<div class="card">
        <div class="card-title">Weekly P&L (XAUUSD)</div>
        <div class="card-value" style="color:{pnl_color};">{pnl_sign}${weekly_pnl}</div>
        <div class="card-sub">Win rate: {wr}%</div>
    </div>""", unsafe_allow_html=True)

with c4:
    st.markdown(f"""<div class="card">
        <div class="card-title">Workouts (Week)</div>
        <div class="card-value">{workouts_count}</div>
        <div class="card-sub">Sessions this week</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 2 — STREAKS + PROGRESS ────────────────────────────────────────────────
st.markdown("#### 🔥 Streaks & Weekly Goals")
s1, s2, s3 = st.columns(3)

with s1:
    st.plotly_chart(gauge_chart(task_streak, 30, "📅 Planning Streak", " days"),
                    use_container_width=True, config={"displayModeBar": False})

with s2:
    st.plotly_chart(gauge_chart(study_streak, 30, "📚 Study Streak", " days"),
                    use_container_width=True, config={"displayModeBar": False})

with s3:
    st.plotly_chart(gauge_chart(workout_streak, 30, "🏋️ Workout Streak", " days"),
                    use_container_width=True, config={"displayModeBar": False})

# Weekly goal progress bars
st.markdown("**Weekly Goal Progress**")
pg1, pg2, pg3 = st.columns(3)
with pg1:
    target_study = 10.0
    st.markdown(f"📚 Study Hours: **{study_hours_week}h** / {target_study}h")
    st.progress(progress_value(study_hours_week, target_study))

with pg2:
    target_trades = 10
    st.markdown(f"📈 Trades: **{len(trades_week)}** / {target_trades}")
    st.progress(progress_value(len(trades_week), target_trades))

with pg3:
    target_wo = 4
    st.markdown(f"🏋️ Workouts: **{workouts_count}** / {target_wo}")
    st.progress(progress_value(workouts_count, target_wo))

st.markdown("<br>", unsafe_allow_html=True)

# ── Row 3 — CHARTS ────────────────────────────────────────────────────────────
st.markdown("#### 📊 Quick Charts")
ch1, ch2 = st.columns(2)

with ch1:
    # Study hours per tool this week
    if not study_week.empty:
        tool_hours = study_week.groupby("tool")["duration"].sum().reset_index()
        tool_hours["hours"] = tool_hours["duration"] / 60
        fig = bar_chart(tool_hours, "tool", "hours", "📚 Study Hours by Tool (This Week)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("📚 No study sessions logged this week.")

with ch2:
    # Win/Loss donut this week
    if not trades_week.empty:
        outcomes = trades_week["outcome"].value_counts()
        fig = donut_chart(outcomes.index.tolist(), outcomes.values.tolist(),
                          "📈 Trade Outcomes (This Week)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("📈 No trades logged this week.")

# ── Row 4 — INSIGHTS ──────────────────────────────────────────────────────────
st.markdown("#### 💡 Motivational Insights")
insights = generate_insights(all_tasks, study_df, trades_df, workouts_df)
for insight in insights:
    st.markdown(f'<div class="insight">{insight}</div>', unsafe_allow_html=True)

# ── Sidebar date context ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style="padding:12px; background:rgba(124,58,237,0.1); border-radius:10px;
         border:1px solid rgba(124,58,237,0.2); margin-bottom:12px;">
        <div style="font-size:0.78rem; color:#64748B; text-transform:uppercase; letter-spacing:0.08em;">
            Today
        </div>
        <div style="font-size:1.1rem; font-weight:700; color:#E2E8F0;">
            {today.strftime('%A, %d %B %Y')}
        </div>
    </div>
    """, unsafe_allow_html=True)
