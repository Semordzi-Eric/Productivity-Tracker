"""
pages/5_Fitness_Tracker.py  (enhanced)
----------------------------------------
Workout logging with: quick-log presets, clone-last, CSV import.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import (init_db, add_workout, get_all_workouts, delete_workout,
                          upsert_body_metric, get_all_body_metrics)
from utils.calculations import total_calories, workout_intensity_score
from utils.charts import bar_chart, line_chart, donut_chart, gauge_chart, progress_value
from utils.smart_defaults import get_last_workout, QUICK_WORKOUT_PRESETS
from utils.import_parser import parse_fitness_csv

st.set_page_config(page_title="Fitness Tracker", page_icon="🏋️", layout="wide")
init_db()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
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
.stProgress > div > div > div > div { background:linear-gradient(90deg,#7C3AED,#06B6D4); border-radius:99px; }
[data-testid="stMetricValue"] { font-size:1.6rem !important; font-weight:700 !important; color:#7C3AED !important; }
#MainMenu, footer { visibility: hidden; }
</style>""", unsafe_allow_html=True)

st.markdown('<div class="section-header">🏋️ Fitness & Health Tracker</div>', unsafe_allow_html=True)

wo_df      = get_all_workouts()
metrics_df = get_all_body_metrics()
today      = date.today()
week_start = today - timedelta(days=today.weekday())

if not wo_df.empty:
    wo_df["workout_date"] = pd.to_datetime(wo_df["workout_date"])

wo_week = wo_df[wo_df["workout_date"] >= str(week_start)] if not wo_df.empty else pd.DataFrame()

sessions_week  = len(wo_week)
total_cal_week = round(wo_week["calories_burned"].sum()) if not wo_week.empty else 0
jog_sessions   = int((wo_week["jogging_mins"] > 0).sum()) if not wo_week.empty else 0
avg_intensity  = round(wo_week["intensity_score"].mean(), 1) if not wo_week.empty else 0.0

k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("🏋️ Sessions (Week)", str(sessions_week))
k2.metric("🔥 Calories (Week)", f"{total_cal_week} kcal")
k3.metric("🏃 Jog Sessions",   str(jog_sessions),
          delta="✅ Goal met" if jog_sessions >= 2 else "⚠️ Need 2+")
k4.metric("⚡ Avg Intensity",  f"{avg_intensity}/10")
k5.metric("📋 Total Sessions", str(len(wo_df)))
st.markdown("<br>", unsafe_allow_html=True)

tab_quick, tab_charts, tab_log, tab_add, tab_body, tab_import = st.tabs(
    ["🚀 Quick Log","📊 Analytics","📋 Workout Log","➕ Log Workout","⚖️ Body Metrics","📂 Import CSV"])

# ─── Quick Log ────────────────────────────────────────────────────────────────
with tab_quick:
    st.markdown("#### 🚀 One-Click Workout Presets")
    st.markdown("Instantly log a workout session with pre-filled values:")
    cols = st.columns(3)
    for i, preset in enumerate(QUICK_WORKOUT_PRESETS):
        with cols[i % 3]:
            if st.button(preset["label"], key=f"qwfp_{i}", use_container_width=True):
                cal  = total_calories(preset["skipping_mins"], preset["dumbbell_sets"],
                                       preset["pushups"], preset["jogging_mins"])
                intn = workout_intensity_score(preset["skipping_mins"], preset["dumbbell_sets"],
                                               preset["pushups"], preset["jogging_mins"])
                add_workout(date.today(), preset["skipping_mins"], preset["dumbbell_sets"],
                            preset["pushups"], preset["jogging_km"], preset["jogging_mins"],
                            cal, intn, "Quick log preset")
                st.success(f"✅ {preset['label']} logged! {cal} kcal | Intensity {intn}/10")
                st.rerun()

    # Clone last
    last = get_last_workout(wo_df)
    if last:
        st.markdown("---")
        st.markdown(f"**🔁 Clone Last Workout** — *Skip:{last.get('skipping_mins',0)}min · "
                    f"DB:{last.get('dumbbell_sets',0)} sets · Pushups:{last.get('pushups',0)} · "
                    f"Jog:{last.get('jogging_mins',0)}min*")
        if st.button("🔁 Clone & Log Today", key="clone_wo_quick"):
            lw = last
            cal  = total_calories(int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                                   int(lw["pushups"]), int(lw["jogging_mins"]))
            intn = workout_intensity_score(int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                                           int(lw["pushups"]), int(lw["jogging_mins"]))
            add_workout(date.today(), int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                        int(lw["pushups"]), float(lw["jogging_km"]), int(lw["jogging_mins"]),
                        cal, intn, "Cloned from last workout")
            st.success(f"✅ Last workout cloned! {cal} kcal"); st.rerun()

# ─── Analytics ───────────────────────────────────────────────────────────────
with tab_charts:
    if wo_df.empty:
        st.info("No workouts yet. Add your first session.")
    else:
        wo_df["week"] = wo_df["workout_date"].dt.strftime("W%W %Y")
        wk = wo_df.groupby("week").agg(sessions=("id","count"), calories=("calories_burned","sum"),
                                        intensity=("intensity_score","mean")).reset_index()
        c1,c2 = st.columns(2)
        with c1:
            st.plotly_chart(bar_chart(wk,"week","sessions","📅 Weekly Sessions"), use_container_width=True, config={"displayModeBar":False})
        with c2:
            st.plotly_chart(line_chart(wk,"week","calories","🔥 Weekly Calories",fill=True), use_container_width=True, config={"displayModeBar":False})
        c3,c4 = st.columns(2)
        with c3:
            act = {"Skipping(min)":wo_df["skipping_mins"].sum(), "Dumbbell(sets)":wo_df["dumbbell_sets"].sum(),
                   "Pushups":wo_df["pushups"].sum(), "Jogging(min)":wo_df["jogging_mins"].sum()}
            act_df = pd.DataFrame({"Activity":list(act.keys()),"Volume":list(act.values())})
            st.plotly_chart(bar_chart(act_df,"Activity","Volume","💪 Activity Volume"), use_container_width=True, config={"displayModeBar":False})
        with c4:
            st.plotly_chart(line_chart(wk,"week","intensity","⚡ Avg Intensity"), use_container_width=True, config={"displayModeBar":False})

# ─── Workout Log ──────────────────────────────────────────────────────────────
with tab_log:
    if wo_df.empty:
        st.info("No workouts yet.")
    else:
        display = wo_df.copy()
        display["workout_date"] = display["workout_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(display[["workout_date","skipping_mins","dumbbell_sets","pushups",
                               "jogging_km","jogging_mins","calories_burned","intensity_score","notes"]].rename(
            columns={"workout_date":"Date","skipping_mins":"Skip(min)","dumbbell_sets":"DB(sets)",
                     "pushups":"Pushups","jogging_km":"Jog(km)","jogging_mins":"Jog(min)",
                     "calories_burned":"Calories","intensity_score":"Intensity","notes":"Notes"}),
            use_container_width=True, hide_index=True)
        st.markdown("---")
        d1,_ = st.columns([2,6])
        with d1:
            del_id = st.number_input("Delete by ID", min_value=1, step=1, value=1)
            if st.button("🗑️ Delete"):
                delete_workout(int(del_id)); st.success("Deleted."); st.rerun()

# ─── Log Workout ──────────────────────────────────────────────────────────────
with tab_add:
    last = get_last_workout(wo_df)
    if last:
        st.markdown(f"**🔁 Clone Last:** *Skip:{last.get('skipping_mins',0)}min · DB:{last.get('dumbbell_sets',0)} · Push:{last.get('pushups',0)} · Jog:{last.get('jogging_mins',0)}min*")
        if st.button("🔁 Clone & Log Today", key="clone_wo_add"):
            lw = last
            cal  = total_calories(int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                                   int(lw["pushups"]), int(lw["jogging_mins"]))
            intn = workout_intensity_score(int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                                           int(lw["pushups"]), int(lw["jogging_mins"]))
            add_workout(date.today(), int(lw["skipping_mins"]), int(lw["dumbbell_sets"]),
                        int(lw["pushups"]), float(lw["jogging_km"]), int(lw["jogging_mins"]),
                        cal, intn, "Cloned")
            st.success(f"✅ Cloned! {cal} kcal"); st.rerun()
        st.markdown("---")

    with st.form("add_workout_form", clear_on_submit=True):
        w_date = st.date_input("📆 Date", value=date.today())
        wc1,wc2 = st.columns(2)
        with wc1:
            skipping_mins = st.slider("🪢 Skipping (min)",   0, 120, 0, 5)
            dumbbell_sets = st.slider("🏋️ Dumbbell Sets",   0, 50,  0, 1)
        with wc2:
            pushups      = st.slider("💪 Pushups",           0, 500, 0, 5)
            jogging_mins = st.slider("🏃 Jogging (min)",     0, 180, 0, 5)
            jogging_km   = st.number_input("🏃 Jogging (km)", 0.0, 50.0, 0.0, 0.5, format="%.1f")

        cal  = total_calories(skipping_mins, dumbbell_sets, pushups, jogging_mins)
        intn = workout_intensity_score(skipping_mins, dumbbell_sets, pushups, jogging_mins)
        p1,p2 = st.columns(2)
        p1.metric("🔥 Est. Calories", f"{cal} kcal")
        p2.metric("⚡ Intensity",     f"{intn}/10")
        notes = st.text_area("📝 Notes", placeholder="How did it feel?", height=70)

        if st.form_submit_button("💾 Save Workout", use_container_width=True):
            if any([skipping_mins, dumbbell_sets, pushups, jogging_mins]):
                add_workout(w_date, skipping_mins, dumbbell_sets, pushups,
                            jogging_km, jogging_mins, cal, intn, notes.strip())
                st.success(f"✅ Workout logged — {cal} kcal | Intensity: {intn}/10"); st.rerun()
            else:
                st.warning("Log at least one activity.")

# ─── Body Metrics ─────────────────────────────────────────────────────────────
with tab_body:
    bm1,bm2 = st.columns([1,2])
    with bm1:
        with st.form("body_metrics_form", clear_on_submit=True):
            bm_date   = st.date_input("📆 Date", value=date.today())
            weight_kg = st.number_input("⚖️ Weight (kg)", 30.0, 250.0, 75.0, 0.1, format="%.1f")
            waist_cm  = st.number_input("📏 Waist (cm)",  40.0, 200.0, 85.0, 0.5, format="%.1f")
            if st.form_submit_button("💾 Save", use_container_width=True):
                upsert_body_metric(bm_date, weight_kg, waist_cm)
                st.success("✅ Saved!"); st.rerun()
    with bm2:
        if not metrics_df.empty:
            m_df = metrics_df.copy()
            m_df["metric_date"] = pd.to_datetime(m_df["metric_date"])
            m_df = m_df.sort_values("metric_date")
            st.plotly_chart(line_chart(m_df,"metric_date",["weight_kg","waist_cm"],"📉 Body Metrics"),
                            use_container_width=True, config={"displayModeBar":False})
            st.dataframe(m_df[["metric_date","weight_kg","waist_cm"]].rename(
                columns={"metric_date":"Date","weight_kg":"Weight(kg)","waist_cm":"Waist(cm)"}),
                use_container_width=True, hide_index=True)
        else:
            st.info("No metrics logged yet.")

# ─── Import CSV ───────────────────────────────────────────────────────────────
with tab_import:
    st.markdown("##### 📂 Import Fitness Log from CSV")
    st.markdown("Auto-detects: `date`, `skipping_mins`, `dumbbell_sets`, `pushups`, `jogging_mins`, `jogging_km`")
    uploaded = st.file_uploader("Choose CSV", type=["csv"], key="fit_csv_up")
    if uploaded:
        parsed_df, err = parse_fitness_csv(uploaded)
        if err:
            st.error(f"❌ {err}")
        elif parsed_df is not None and not parsed_df.empty:
            st.success(f"✅ Detected {len(parsed_df)} workouts:")
            st.dataframe(parsed_df, use_container_width=True, hide_index=True)
            if st.button("📥 Import All Workouts", use_container_width=True):
                count = 0
                for _, row in parsed_df.iterrows():
                    try:
                        skip = int(row.get("skipping_mins",0))
                        db   = int(row.get("dumbbell_sets",0))
                        pu   = int(row.get("pushups",0))
                        jm   = int(row.get("jogging_mins",0))
                        jk   = float(row.get("jogging_km",0.0))
                        cal  = total_calories(skip, db, pu, jm)
                        intn = workout_intensity_score(skip, db, pu, jm)
                        add_workout(row["workout_date"], skip, db, pu, jk, jm, cal, intn,
                                    str(row.get("notes","")))
                        count += 1
                    except Exception as e:
                        st.warning(f"Skipped: {e}")
                st.success(f"✅ Imported {count} workouts!"); st.rerun()
    st.markdown("**Example format:**")
    st.code("date,skipping_mins,dumbbell_sets,pushups,jogging_mins,jogging_km\n2026-03-29,15,8,30,20,3.0", language="csv")
