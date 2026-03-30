"""
pages/2_Daily_Planner.py  (enhanced)
--------------------------------------
7 PM – 11 PM time-block planner — now with schedule templates,
copy-yesterday, smart time defaults, and automation prompt.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import init_db, add_task, get_tasks_by_date, toggle_task_complete, delete_task, get_all_tasks
from utils.calculations import productivity_score, weighted_productivity_score
from utils.smart_defaults import (
    current_time_slot, get_time_based_prompt, get_suggested_category,
    SCHEDULE_TEMPLATES
)

st.set_page_config(page_title="Daily Planner — Performance Tracker", page_icon="📅", layout="wide")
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
.prompt-banner { border-radius:10px; padding:10px 16px; margin-bottom:14px; font-size:0.9rem; }
.prompt-tip    { background:rgba(6,182,212,0.1); border:1px solid rgba(6,182,212,0.3); color:#67E8F9; }
.prompt-warning{ background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3); color:#FCD34D; }
.prompt-info   { background:rgba(124,58,237,0.1); border:1px solid rgba(124,58,237,0.3); color:#C4B5FD; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

CAT_COLORS = {"Data Analysis":"#06B6D4","Trading":"#10B981","Workout":"#F59E0B","Rest":"#8B5CF6","Other":"#64748B"}
CAT_ICONS  = {"Data Analysis":"📊","Trading":"📈","Workout":"🏋️","Rest":"😴","Other":"📌"}
TIMES = [f"{h:02d}:{m:02d}" for h in range(19, 23) for m in range(0, 60, 15)]

st.markdown('<div class="section-header">📅 Daily Planner — Evening Blocks (7 PM – 11 PM)</div>',
            unsafe_allow_html=True)

# ── Smart prompt ──────────────────────────────────────────────────────────────
prompt_msg, prompt_type = get_time_based_prompt()
st.markdown(f'<div class="prompt-banner prompt-{prompt_type}">{prompt_msg}</div>',
            unsafe_allow_html=True)

# ── Date selector + smart actions ─────────────────────────────────────────────
col_date, col_tpl, col_yesterday, col_spacer = st.columns([1.5, 2, 2, 3])

with col_date:
    selected_date = st.date_input("📆 Date", value=date.today(), label_visibility="collapsed")

with col_tpl:
    with st.popover("📋 Load Template"):
        tpl_name = st.selectbox("Template", list(SCHEDULE_TEMPLATES.keys()), key="tpl_pick")
        if st.button("✅ Apply Template", key="apply_tpl", use_container_width=True):
            for t in SCHEDULE_TEMPLATES[tpl_name]:
                add_task(selected_date, t["task_name"], t["category"],
                         t["start_time"], t["duration"], t.get("notes",""))
            st.success(f"Loaded {len(SCHEDULE_TEMPLATES[tpl_name])} tasks!")
            st.rerun()

with col_yesterday:
    if st.button("🔁 Copy Yesterday's Tasks"):
        yesterday = selected_date - timedelta(days=1)
        yest_tasks = get_tasks_by_date(yesterday)
        if not yest_tasks.empty:
            for _, row in yest_tasks.iterrows():
                add_task(selected_date, row["task_name"], row["category"],
                         row["start_time"], row["duration"], row.get("notes",""))
            st.success(f"✅ Copied {len(yest_tasks)} tasks from yesterday!")
            st.rerun()
        else:
            st.warning("No tasks found for yesterday.")

tasks_df = get_tasks_by_date(selected_date)

# ── Score banner ──────────────────────────────────────────────────────────────
if not tasks_df.empty:
    simple_score   = productivity_score(tasks_df)
    weighted_score = weighted_productivity_score(tasks_df)
    m1, m2, m3 = st.columns(3)
    m1.metric("✅ Task Completion",   f"{simple_score}%")
    m2.metric("⚖️ Weighted Score",    f"{weighted_score}%")
    m3.metric("📋 Tasks Done",
              f"{int(tasks_df['completed'].sum())} / {len(tasks_df)}")
    st.progress(min(weighted_score / 100, 1.0))
    st.markdown("<br>", unsafe_allow_html=True)

# ── Time-block grid ───────────────────────────────────────────────────────────
st.markdown("#### 🕐 Today's Time Blocks")

if tasks_df.empty:
    st.markdown("""
    <div style="text-align:center; padding:40px; color:#64748B;
        background:rgba(26,26,46,0.5); border-radius:14px; border:1px dashed rgba(124,58,237,0.25);">
        <div style="font-size:2.5rem;">📋</div>
        <div style="margin-top:8px;">No tasks planned yet. Load a template or add tasks below.</div>
    </div>
    """, unsafe_allow_html=True)
else:
    for _, row in tasks_df.sort_values("start_time").iterrows():
        cat   = row["category"]
        color = CAT_COLORS.get(cat, "#64748B")
        icon  = CAT_ICONS.get(cat, "📌")
        done  = bool(row["completed"])
        opacity  = "0.5" if done else "1.0"
        text_dec = "line-through" if done else "none"

        col_check, col_info, col_del = st.columns([0.5, 8.5, 1])
        with col_check:
            checked = st.checkbox("", value=done, key=f"chk_{row['id']}")
            if checked != done:
                toggle_task_complete(int(row["id"]), checked)
                st.rerun()

        with col_info:
            st.markdown(f"""
            <div style="opacity:{opacity}; display:flex; align-items:center; gap:12px;
                 background:rgba(26,26,46,0.8); border:1px solid {color}33;
                 border-left:3px solid {color}; border-radius:10px; padding:10px 16px;">
                <span style="font-size:1.2rem;">{icon}</span>
                <div>
                    <div style="font-weight:600; color:#E2E8F0; text-decoration:{text_dec};">{row['task_name']}</div>
                    <div style="font-size:0.78rem; color:#64748B; margin-top:2px;">
                        🕐 {row['start_time']} &nbsp;·&nbsp; ⏱ {row['duration']} min
                        &nbsp;·&nbsp; <span style="color:{color}; font-weight:600;">{cat}</span>
                    </div>
                    {f'<div style="font-size:0.78rem; color:#475569; margin-top:2px;">📝 {row["notes"]}</div>' if row.get("notes") else ""}
                </div>
            </div>
            """, unsafe_allow_html=True)

        with col_del:
            if st.button("🗑", key=f"del_{row['id']}"):
                delete_task(int(row["id"]))
                st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

# ── Smart task suggestion ─────────────────────────────────────────────────────
suggested_cat  = get_suggested_category()
suggested_time = current_time_slot()

# ── Add Task Form ─────────────────────────────────────────────────────────────
st.markdown("#### ➕ Add New Task")

with st.form("add_task_form", clear_on_submit=True):
    f1, f2, f3 = st.columns([3, 2, 1])
    with f1:
        task_name = st.text_input("Task Name", placeholder="e.g. Study Python Pandas")
    with f2:
        cats = list(CAT_COLORS.keys())
        cat_default = cats.index(suggested_cat) if suggested_cat in cats else 0
        category = st.selectbox("Category", cats, index=cat_default)
    with f3:
        duration = st.number_input("Duration (min)", min_value=5, max_value=240, value=30, step=5)

    f4, f5 = st.columns([2, 6])
    with f4:
        time_default = TIMES.index(suggested_time) if suggested_time in TIMES else 0
        start_time = st.selectbox("Start Time", TIMES, index=time_default)
    with f5:
        notes = st.text_input("Notes (optional)", placeholder="e.g. Focus on data cleaning")

    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        submitted = st.form_submit_button("➕ Add Task", use_container_width=True)
    if submitted:
        if task_name.strip():
            add_task(selected_date, task_name.strip(), category, start_time, duration, notes.strip())
            st.success(f"✅ '{task_name}' added!")
            st.rerun()
        else:
            st.warning("Please enter a task name.")

# ── Summary donut ─────────────────────────────────────────────────────────────
if not tasks_df.empty:
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### 📊 Time Allocation by Category")
    from utils.charts import donut_chart
    cat_time = tasks_df.groupby("category")["duration"].sum().reset_index()
    fig = donut_chart(cat_time["category"].tolist(), cat_time["duration"].tolist(),
                      "⏱ Planned Time by Category")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
