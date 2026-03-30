"""
pages/6_Reports_Insights.py
----------------------------
Weekly/monthly performance reports, weak-area detection, and CSV export.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import (init_db, get_all_tasks, get_all_study_sessions,
                          get_all_trades, get_all_workouts)
from utils.calculations import (weighted_productivity_score, win_rate,
                                  compute_streak, generate_insights, skill_level)
from utils.charts import bar_chart, line_chart, donut_chart
from utils.export import df_to_csv_bytes, build_weekly_report_csv

st.set_page_config(page_title="Reports & Insights — Performance Tracker", page_icon="📋", layout="wide")
init_db()

SHARED_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.card { background: linear-gradient(135deg, rgba(26,26,46,0.95), rgba(22,33,62,0.9));
    border: 1px solid rgba(124,58,237,0.18); border-radius: 14px; padding: 20px 24px; margin-bottom: 14px; }
.section-header { font-size:1.25rem; font-weight:700; color:#E2E8F0;
    padding-bottom:6px; border-bottom:2px solid rgba(124,58,237,0.35); margin-bottom:18px; }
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
.insight { background:rgba(124,58,237,0.12); border-left:3px solid #7C3AED;
    border-radius:0 8px 8px 0; padding:10px 14px; margin-bottom:8px; font-size:0.9rem; color:#CBD5E1; }
.rec-card { background:rgba(16,185,129,0.08); border:1px solid rgba(16,185,129,0.25);
    border-radius:10px; padding:12px 16px; margin-bottom:8px; font-size:0.88rem; color:#A7F3D0; }
.warn-card { background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.25);
    border-radius:10px; padding:12px 16px; margin-bottom:8px; font-size:0.88rem; color:#FECACA; }
[data-testid="stMetricValue"] { font-size:1.6rem !important; font-weight:700 !important; color:#7C3AED !important; }
#MainMenu, footer { visibility: hidden; }
</style>
"""
st.markdown(SHARED_CSS, unsafe_allow_html=True)
st.markdown('<div class="section-header">📋 Reports & Insights</div>', unsafe_allow_html=True)

# ── Load all data ─────────────────────────────────────────────────────────────
tasks_df   = get_all_tasks()
study_df   = get_all_study_sessions()
trades_df  = get_all_trades()
workouts_df = get_all_workouts()

for df, date_col in [(tasks_df,   "task_date"),
                      (study_df,   "session_date"),
                      (trades_df,  "trade_date"),
                      (workouts_df,"workout_date")]:
    if not df.empty:
        df[date_col] = pd.to_datetime(df[date_col])

today = date.today()

# ── Period selector ───────────────────────────────────────────────────────────
period = st.radio("📅 Report Period", ["This Week", "Last Week", "This Month", "Last Month"],
                  horizontal=True)

if period == "This Week":
    start = today - timedelta(days=today.weekday())
    end   = today
elif period == "Last Week":
    start = today - timedelta(days=today.weekday() + 7)
    end   = today - timedelta(days=today.weekday() + 1)
elif period == "This Month":
    start = today.replace(day=1)
    end   = today
else:  # Last Month
    first_this = today.replace(day=1)
    end   = first_this - timedelta(days=1)
    start = end.replace(day=1)

period_label = f"{start.strftime('%d %b')} – {end.strftime('%d %b %Y')}"
st.markdown(f"**Period:** {period_label}")
st.markdown("<br>", unsafe_allow_html=True)

# ── Filter to period ──────────────────────────────────────────────────────────
def filter_df(df, date_col):
    if df.empty: return df
    mask = (df[date_col].dt.date >= start) & (df[date_col].dt.date <= end)
    return df[mask]

t_period  = filter_df(tasks_df,   "task_date")
s_period  = filter_df(study_df,   "session_date")
tr_period = filter_df(trades_df,  "trade_date")
w_period  = filter_df(workouts_df,"workout_date")

# ── Summary KPIs ──────────────────────────────────────────────────────────────
st.markdown("#### 📊 Period Summary")
k1, k2, k3, k4 = st.columns(4)

study_hours = round(s_period["duration"].sum() / 60, 1) if not s_period.empty else 0.0
wr          = win_rate(tr_period) if not tr_period.empty else 0.0
pnl         = round(tr_period["pnl"].sum(), 2) if not tr_period.empty else 0.0
wo_count    = len(w_period)
task_score  = weighted_productivity_score(t_period) if not t_period.empty else 0.0

k1.metric("📊 Productivity",  f"{task_score}%")
k2.metric("📚 Study Hours",   f"{study_hours}h")
k3.metric("📈 Trading P&L",   f"{'+'if pnl>=0 else ''}${pnl}")
k4.metric("🏋️ Workouts",     str(wo_count))

st.markdown("<br>", unsafe_allow_html=True)

# ── Charts row ────────────────────────────────────────────────────────────────
st.markdown("#### 📈 Period Charts")
c1, c2, c3 = st.columns(3)

with c1:
    if not s_period.empty:
        tool_h = s_period.groupby("tool")["duration"].sum().reset_index()
        tool_h["hours"] = tool_h["duration"] / 60
        fig = bar_chart(tool_h, "tool", "hours", "📚 Study hours by Tool")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No study sessions in this period.")

with c2:
    if not tr_period.empty:
        outcomes = tr_period["outcome"].value_counts()
        fig = donut_chart(outcomes.index.tolist(), outcomes.values.tolist(),
                          "🏆 Trade Outcomes")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No trades in this period.")

with c3:
    if not w_period.empty:
        act = {
            "Skipping": w_period["skipping_mins"].sum(),
            "Dumbbell": w_period["dumbbell_sets"].sum(),
            "Pushups":  w_period["pushups"].sum(),
            "Jogging":  w_period["jogging_mins"].sum(),
        }
        act_df = pd.DataFrame({"Activity": list(act.keys()), "Volume": list(act.values())})
        fig = bar_chart(act_df, "Activity", "Volume", "💪 Workout Volume")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No workouts in this period.")

st.markdown("<br>", unsafe_allow_html=True)

# ── Weak area detection ───────────────────────────────────────────────────────
st.markdown("#### ⚠️ Weak Areas & Recommendations")

weak_areas = []
recommendations = []

# Study
if study_hours < 5:
    weak_areas.append(f"📚 Low study hours ({study_hours}h) — below the 5h minimum threshold.")
    recommendations.append("📚 Schedule at least 1h of focused study each evening (7–8 PM block).")

# Trading
if not tr_period.empty and wr < 40:
    weak_areas.append(f"📈 Win rate is {wr}% — below the 40% benchmark.")
    recommendations.append("📈 Review losing trades for pattern: are you entering too early or using the wrong setup?")
if tr_period.empty:
    weak_areas.append("📈 No trades logged this period.")

# Fitness
if wo_count < 3:
    weak_areas.append(f"🏋️ Only {wo_count} workout session(s) — aim for at least 4/week.")
    recommendations.append("🏋️ Block 7:30–8:30 PM every Mon/Wed/Fri/Sat for workouts.")

jog_days = int((w_period["jogging_mins"] > 0).sum()) if not w_period.empty else 0
if jog_days < 2:
    weak_areas.append(f"🏃 Only {jog_days} jog session(s) — minimum is 2×/week.")
    recommendations.append("🏃 Add a 20-min jog on Tuesday and Thursday evenings.")

# Productivity
if task_score < 60:
    weak_areas.append(f"📋 Task completion is {task_score}% — many planned tasks are not being finished.")
    recommendations.append("📋 Plan fewer tasks per day (3–4 max) with realistic time blocks.")

if not weak_areas:
    st.markdown('<div class="rec-card">🎉 No weak areas detected — excellent performance this period!</div>',
                unsafe_allow_html=True)
else:
    st.markdown("**🔴 Areas Needing Attention**")
    for w in weak_areas:
        st.markdown(f'<div class="warn-card">{w}</div>', unsafe_allow_html=True)
    st.markdown("<br>**💡 Recommendations**", unsafe_allow_html=True)
    for r in recommendations:
        st.markdown(f'<div class="rec-card">{r}</div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Best day analysis ─────────────────────────────────────────────────────────
st.markdown("#### 🏆 Best Performing Days")

if not s_period.empty:
    best_study = s_period.groupby(s_period["session_date"].dt.date)["duration"].sum()
    if not best_study.empty:
        best_day = best_study.idxmax()
        st.markdown(f"**📚 Best Study Day:** {best_day} — {round(best_study.max()/60,1)}h studied")

if not tr_period.empty:
    best_trade_day = tr_period.groupby(tr_period["trade_date"].dt.date)["pnl"].sum().idxmax()
    best_pnl_day   = tr_period.groupby(tr_period["trade_date"].dt.date)["pnl"].sum().max()
    st.markdown(f"**📈 Best Trading Day:** {best_trade_day} — ${best_pnl_day:+.2f}")

if not w_period.empty:
    best_workout = w_period.loc[w_period["intensity_score"].idxmax()]
    st.markdown(f"**🏋️ Best Workout Day:** {pd.to_datetime(best_workout['workout_date']).strftime('%Y-%m-%d')} — Intensity: {best_workout['intensity_score']}/10")

st.markdown("<br>", unsafe_allow_html=True)

# ── AI Rule-based Insights ────────────────────────────────────────────────────
st.markdown("#### 💡 Automated Insights")
insights = generate_insights(tasks_df, study_df, trades_df, workouts_df)
for insight in insights:
    st.markdown(f'<div class="insight">{insight}</div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Export ────────────────────────────────────────────────────────────────────
st.markdown("#### 📥 Export Report")
ec1, ec2, ec3, ec4 = st.columns(4)

with ec1:
    if not t_period.empty:
        st.download_button("📥 Tasks CSV", df_to_csv_bytes(t_period),
                           f"tasks_{period_label}.csv", "text/csv")
    else:
        st.button("📥 Tasks CSV", disabled=True)

with ec2:
    if not s_period.empty:
        st.download_button("📥 Study CSV", df_to_csv_bytes(s_period),
                           f"study_{period_label}.csv", "text/csv")
    else:
        st.button("📥 Study CSV", disabled=True)

with ec3:
    if not tr_period.empty:
        st.download_button("📥 Trades CSV", df_to_csv_bytes(tr_period),
                           f"trades_{period_label}.csv", "text/csv")
    else:
        st.button("📥 Trades CSV", disabled=True)

with ec4:
    bundle = build_weekly_report_csv(t_period, s_period, tr_period, w_period, period_label)
    st.download_button("📦 Full Report Bundle", bundle,
                       f"full_report_{period_label}.csv", "text/csv")
