"""
pages/3_Data_Analysis_Tracker.py  (enhanced)
---------------------------------------------
Study tracker with: smart topic suggestions, CSV import, clone-last-session.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
from datetime import date, timedelta

from database.db import init_db, add_study_session, get_all_study_sessions, delete_study_session
from utils.calculations import skill_level, study_weekly_consistency
from utils.charts import bar_chart, line_chart, donut_chart, progress_value
from utils.smart_defaults import get_frequent_topics, get_recent_topics, predict_study_duration, get_last_study_session
from utils.import_parser import parse_study_csv

st.set_page_config(page_title="Data Analysis Tracker", page_icon="📊", layout="wide")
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

TOOLS = ["Python", "SQL", "Excel", "Power BI"]
DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]
TOOL_COLORS = {"Python":"#06B6D4","SQL":"#10B981","Excel":"#F59E0B","Power BI":"#7C3AED"}
TOOL_ICONS  = {"Python":"🐍","SQL":"🗄️","Excel":"📗","Power BI":"📊"}
WEEKLY_GOAL = 10.0

st.markdown('<div class="section-header">📊 Data Analysis Learning Tracker</div>', unsafe_allow_html=True)

df = get_all_study_sessions()
if not df.empty:
    df["session_date"] = pd.to_datetime(df["session_date"])
    df["hours"] = df["duration"] / 60

today = date.today()
week_start = today - timedelta(days=today.weekday())
df_week = df[df["session_date"] >= str(week_start)] if not df.empty else pd.DataFrame()

total_hours = round(df["hours"].sum(), 1) if not df.empty else 0.0
week_hours  = round(df_week["hours"].sum(), 1) if not df_week.empty else 0.0

k1,k2,k3,k4 = st.columns(4)
k1.metric("📚 Total Hours", f"{total_hours}h")
k2.metric("📅 This Week",   f"{week_hours}h", delta=f"{round(week_hours-WEEKLY_GOAL,1)}h vs goal")
k3.metric("📋 Total Sessions", str(len(df)))
k4.metric("🗓️ Sessions (Week)", str(len(df_week)))
st.markdown("<br>", unsafe_allow_html=True)

st.markdown("#### 🎯 Skill Progression")
skill_cols = st.columns(4)
thresholds = [0, 10, 25, 50, 100]
for col, tool in zip(skill_cols, TOOLS):
    td = df[df["tool"] == tool] if not df.empty else pd.DataFrame()
    th = round(td["hours"].sum(), 1) if not td.empty else 0.0
    lv = skill_level(th)
    cc = TOOL_COLORS[tool]
    icon = TOOL_ICONS[tool]
    next_t = next((t for t in thresholds if t > th), 100)
    with col:
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(26,26,46,0.95),rgba(22,33,62,0.9));
             border:1px solid {cc}33; border-radius:14px; padding:18px; text-align:center; margin-bottom:8px;">
            <div style="font-size:1.8rem;">{icon}</div>
            <div style="font-weight:700; color:#E2E8F0;">{tool}</div>
            <div style="font-size:0.78rem; color:{cc}; font-weight:600; background:{cc}18; border-radius:99px;
                 padding:2px 12px; display:inline-block; margin:6px 0 8px;">{lv}</div>
            <div style="font-size:1.4rem; font-weight:700; color:#E2E8F0;">{th}h</div>
            <div style="font-size:0.75rem; color:#64748B;">Next: {next_t}h</div>
        </div>""", unsafe_allow_html=True)
        st.progress(progress_value(th, next_t))

st.markdown("<br>", unsafe_allow_html=True)
st.markdown(f"**Weekly Goal:** {WEEKLY_GOAL}h &nbsp;·&nbsp; **Logged:** {week_hours}h", unsafe_allow_html=True)
st.progress(progress_value(week_hours, WEEKLY_GOAL))
st.markdown("<br>", unsafe_allow_html=True)

tab_charts, tab_log, tab_add, tab_import = st.tabs(["📊 Charts","📋 Session Log","➕ Log Session","📂 Import CSV"])

with tab_charts:
    if df.empty:
        st.info("No sessions yet. Log your first session.")
    else:
        c1,c2 = st.columns(2)
        with c1:
            th_df = df.groupby("tool")["hours"].sum().reset_index()
            st.plotly_chart(bar_chart(th_df,"tool","hours","📚 Hours by Tool"), use_container_width=True, config={"displayModeBar":False})
        with c2:
            weekly = study_weekly_consistency(df)
            if not weekly.empty:
                st.plotly_chart(line_chart(weekly,"week","hours","📅 Weekly Trend",fill=True), use_container_width=True, config={"displayModeBar":False})
        c3,c4 = st.columns(2)
        with c3:
            ddf = df["difficulty"].value_counts().reset_index(); ddf.columns=["d","c"]
            st.plotly_chart(donut_chart(ddf["d"].tolist(),ddf["c"].tolist(),"🎯 By Difficulty"), use_container_width=True, config={"displayModeBar":False})
        with c4:
            tdf = df["tool"].value_counts().reset_index(); tdf.columns=["t","c"]
            st.plotly_chart(donut_chart(tdf["t"].tolist(),tdf["c"].tolist(),"🛠️ By Tool"), use_container_width=True, config={"displayModeBar":False})

with tab_log:
    if df.empty:
        st.info("No sessions yet.")
    else:
        display = df.copy()
        display["session_date"] = display["session_date"].dt.strftime("%Y-%m-%d")
        st.dataframe(display[["session_date","tool","topic","duration","hours","difficulty","notes"]].rename(
            columns={"session_date":"Date","tool":"Tool","topic":"Topic","duration":"Mins","hours":"Hrs","difficulty":"Level","notes":"Notes"}),
            use_container_width=True, hide_index=True)
        st.markdown("---")
        d1,_ = st.columns([2,6])
        with d1:
            del_id = st.number_input("Delete session by ID", min_value=1, step=1, value=1)
            if st.button("🗑️ Delete"):
                delete_study_session(int(del_id)); st.success("Deleted."); st.rerun()

with tab_add:
    last = get_last_study_session(df)
    if last:
        st.markdown(f"**🔁 Clone Last:** *{last.get('tool','?')} · {last.get('topic','?')} · {last.get('duration','?')} min*")
        if st.button("🔁 Clone & Log Today"):
            add_study_session(date.today(), last["topic"], last["tool"], last["duration"], last["difficulty"], "Cloned")
            st.success(f"✅ Cloned: {last['tool']} — {last['topic']}"); st.rerun()
        st.markdown("---")

    with st.form("add_study_form", clear_on_submit=True):
        a1,a2 = st.columns(2)
        with a1:
            s_date = st.date_input("📆 Date", value=date.today())
            tool   = st.selectbox("🛠️ Tool", TOOLS)
            diff   = st.selectbox("📶 Difficulty", DIFFICULTIES)
        with a2:
            freq_topics = get_frequent_topics(df, tool) if not df.empty else []
            recent      = get_recent_topics(df) if not df.empty else []
            suggestions = list(dict.fromkeys(freq_topics + recent))[:8]

            if suggestions:
                use_sug = st.selectbox("💡 Recent Topics", ["— Type manually —"] + suggestions)
            else:
                use_sug = "— Type manually —"

            topic_dflt = "" if use_sug == "— Type manually —" else use_sug
            topic    = st.text_input("📖 Topic", value=topic_dflt, placeholder="e.g. Pandas GroupBy")
            pred_dur = predict_study_duration(df, tool) if not df.empty else 60
            duration = st.slider("⏱️ Duration (min)", 5, 300, value=pred_dur, step=5)
            notes    = st.text_area("📝 Notes", placeholder="Key takeaways…", height=80)

        if st.form_submit_button("💾 Save Session", use_container_width=True):
            t = topic.strip() or (use_sug if use_sug != "— Type manually —" else "")
            if t:
                add_study_session(s_date, t, tool, duration, diff, notes.strip())
                st.success(f"✅ Logged {duration} min of {tool}"); st.rerun()
            else:
                st.warning("Please enter a topic.")

with tab_import:
    st.markdown("##### 📂 Import Study Log from CSV")
    st.markdown("Upload a CSV. Parser auto-detects: `date`, `topic`, `tool`, `duration`, `difficulty`, `notes`.")
    uploaded = st.file_uploader("Choose CSV", type=["csv"], key="study_csv_up")
    if uploaded:
        parsed_df, err = parse_study_csv(uploaded)
        if err:
            st.error(f"❌ {err}")
        elif parsed_df is not None and not parsed_df.empty:
            st.success(f"✅ Detected {len(parsed_df)} sessions:")
            st.dataframe(parsed_df, use_container_width=True, hide_index=True)
            if st.button("📥 Import All", use_container_width=True):
                count = 0
                for _, row in parsed_df.iterrows():
                    try:
                        add_study_session(row["session_date"], row["topic"], row["tool"],
                                          int(row["duration"]), row["difficulty"], str(row.get("notes","")))
                        count += 1
                    except Exception as e:
                        st.warning(f"Skipped: {e}")
                st.success(f"✅ Imported {count} sessions!"); st.rerun()
    st.markdown("**Example format:**")
    st.code("date,topic,tool,duration,difficulty\n2026-03-29,Pandas GroupBy,Python,60,Intermediate", language="csv")
