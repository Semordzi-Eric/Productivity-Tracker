"""
pages/7_Quick_Log.py
---------------------
Central quick-log hub: live timers, one-click logging, automation rules,
clone-last-session, and time-based smart prompts.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, date
import pandas as pd

from database.db import (init_db, add_study_session, add_workout, add_trade,
                          add_task, get_all_study_sessions, get_all_workouts,
                          get_all_trades, get_tasks_by_date)
from utils.calculations import total_calories, workout_intensity_score, calculate_pnl
from utils.smart_defaults import (
    get_time_based_prompt, get_suggested_category, current_time_slot,
    get_last_study_session, get_last_workout, get_last_trade,
    QUICK_STUDY_PRESETS, QUICK_WORKOUT_PRESETS, QUICK_TRADE_PRESETS,
    evaluate_automation_rules, SCHEDULE_TEMPLATES
)

st.set_page_config(page_title="Quick Log — Performance Tracker", page_icon="⚡", layout="wide")
init_db()

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.section-header { font-size:1.25rem; font-weight:700; color:#E2E8F0;
    padding-bottom:6px; border-bottom:2px solid rgba(124,58,237,0.35); margin-bottom:18px; }
.prompt-banner { border-radius:12px; padding:14px 20px; margin-bottom:18px; font-size:0.95rem; font-weight:500; }
.prompt-tip     { background:rgba(6,182,212,0.1); border:1px solid rgba(6,182,212,0.3); color:#67E8F9; }
.prompt-warning { background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3); color:#FCD34D; }
.prompt-info    { background:rgba(124,58,237,0.1); border:1px solid rgba(124,58,237,0.3); color:#C4B5FD; }
.quick-btn-card { background:linear-gradient(135deg,rgba(26,26,46,0.95),rgba(22,33,62,0.9));
    border:1px solid rgba(124,58,237,0.2); border-radius:14px; padding:18px 20px; margin-bottom:12px; }
.rule-card { background:rgba(239,68,68,0.08); border:1px solid rgba(239,68,68,0.25);
    border-radius:10px; padding:10px 16px; margin-bottom:8px; font-size:0.88rem; color:#FECACA; }
.rule-card-study   { background:rgba(6,182,212,0.08); border-color:rgba(6,182,212,0.3); color:#67E8F9; }
.rule-card-workout { background:rgba(245,158,11,0.08); border-color:rgba(245,158,11,0.3); color:#FCD34D; }
.timer-display { font-size:3.5rem; font-weight:700; font-family:monospace;
    text-align:center; color:#7C3AED; letter-spacing:0.05em; }
.timer-label { font-size:0.85rem; text-align:center; color:#64748B; text-transform:uppercase;
    letter-spacing:0.1em; margin-bottom:4px; }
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
.stButton > button:hover { opacity:0.88; }
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
for key, default in {
    "timer_running":  False,
    "timer_start":    None,
    "timer_category": "Study",
    "timer_tool":     "Python",
    "timer_topic":    "",
    "timer_elapsed":  0,
    "quick_log_msg":  "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Load data ─────────────────────────────────────────────────────────────────
study_df    = get_all_study_sessions()
workouts_df = get_all_workouts()
trades_df   = get_all_trades()
tasks_today = get_tasks_by_date(date.today())

last_study   = get_last_study_session(study_df)
last_workout = get_last_workout(workouts_df)
last_trade   = get_last_trade(trades_df)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">⚡ Quick Log — Command Center</div>', unsafe_allow_html=True)

# ── Time-based prompt ─────────────────────────────────────────────────────────
prompt_msg, prompt_type = get_time_based_prompt()
st.markdown(f'<div class="prompt-banner prompt-{prompt_type}">{prompt_msg}</div>',
            unsafe_allow_html=True)

# ── Automation rules ──────────────────────────────────────────────────────────
rules = evaluate_automation_rules(tasks_today, study_df, workouts_df, trades_df)
if rules:
    st.markdown("#### 🔔 Active Reminders")
    for rule in rules:
        cls = f"rule-card-{rule['type']}" if rule["type"] in ["study", "workout"] else "rule-card"
        st.markdown(f'<div class="rule-card {cls}">{rule["message"]}</div>', unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 1 — LIVE TIMER
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("#### ⏱️ Session Timer")

timer_col1, timer_col2 = st.columns([2, 3])

with timer_col1:
    st.markdown('<div class="quick-btn-card">', unsafe_allow_html=True)

    tc1, tc2 = st.columns(2)
    with tc1:
        timer_cat = st.selectbox("Category", ["Study", "Workout", "Trading", "Other"],
                                  key="timer_cat_sel",
                                  index=["Study","Workout","Trading","Other"].index(
                                      st.session_state.timer_category
                                  ) if st.session_state.timer_category in ["Study","Workout","Trading","Other"] else 0)
    with tc2:
        if timer_cat == "Study":
            timer_tool = st.selectbox("Tool", ["Python","SQL","Excel","Power BI"], key="timer_tool_sel")
        else:
            timer_tool = timer_cat
            st.markdown(f"<br><span style='color:#64748B;font-size:0.82rem;'>{timer_cat} session</span>",
                        unsafe_allow_html=True)

    timer_topic = st.text_input("Topic / Label",
                                 value=st.session_state.timer_topic or "",
                                 placeholder="e.g. Pandas groupby, Strategy review…")

    b1, b2 = st.columns(2)
    with b1:
        if not st.session_state.timer_running:
            if st.button("▶ Start Timer", use_container_width=True):
                st.session_state.timer_running  = True
                st.session_state.timer_start    = datetime.now()
                st.session_state.timer_category = timer_cat
                st.session_state.timer_tool     = timer_tool
                st.session_state.timer_topic    = timer_topic
                st.rerun()
        else:
            if st.button("⏹ Stop & Save", use_container_width=True):
                elapsed_secs = int((datetime.now() - st.session_state.timer_start).total_seconds())
                elapsed_mins = max(1, elapsed_secs // 60)
                cat = st.session_state.timer_category
                tool = st.session_state.timer_tool
                topic = st.session_state.timer_topic or f"{tool} Session"

                if cat == "Study":
                    add_study_session(date.today(), topic, tool, elapsed_mins, "Intermediate", "Timer session")
                    st.session_state.quick_log_msg = f"✅ Study session saved: {elapsed_mins} min of {tool} — {topic}"
                elif cat == "Workout":
                    jog = elapsed_mins if elapsed_mins > 10 else 0
                    skip = elapsed_mins if elapsed_mins <= 10 else 0
                    cal = total_calories(skip, 0, 0, jog)
                    intn = workout_intensity_score(skip, 0, 0, jog)
                    add_workout(date.today(), skip, 0, 0, 0.0, jog, cal, intn, "Timer session")
                    st.session_state.quick_log_msg = f"✅ Workout saved: {elapsed_mins} min | {cal} kcal"
                else:
                    add_study_session(date.today(), topic, "Other", elapsed_mins, "Intermediate", f"Timer: {cat}")
                    st.session_state.quick_log_msg = f"✅ {cat} session saved: {elapsed_mins} min"

                st.session_state.timer_running = False
                st.session_state.timer_start   = None
                st.rerun()

    with b2:
        if st.session_state.timer_running:
            if st.button("✖ Cancel", use_container_width=True):
                st.session_state.timer_running = False
                st.session_state.timer_start   = None
                st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

with timer_col2:
    if st.session_state.timer_running and st.session_state.timer_start:
        start_iso = st.session_state.timer_start.isoformat()
        cat_label = st.session_state.timer_category
        tool_label = st.session_state.timer_tool
        topic_label = st.session_state.timer_topic or "Session in progress"

        st.markdown(f"""
        <div style="background:linear-gradient(135deg,rgba(124,58,237,0.12),rgba(6,182,212,0.08));
             border:1px solid rgba(124,58,237,0.3); border-radius:14px; padding:24px; text-align:center;">
            <div style="font-size:0.75rem; color:#64748B; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:8px;">
                {cat_label} · {tool_label}
            </div>
            <div style="font-size:0.9rem; color:#C4B5FD; margin-bottom:12px;">{topic_label}</div>
            <div id="live-timer" style="font-size:3.5rem; font-weight:700; font-family:monospace;
                 color:#7C3AED; letter-spacing:0.05em;">00:00:00</div>
            <div style="font-size:0.75rem; color:#64748B; margin-top:8px;">Timer running · click Stop & Save to log</div>
        </div>
        <script>
            const start = new Date("{start_iso}");
            function tick() {{
                const diff = Math.floor((new Date() - start) / 1000);
                const h = Math.floor(diff / 3600);
                const m = Math.floor((diff % 3600) / 60);
                const s = diff % 60;
                const el = document.getElementById('live-timer');
                if (el) el.textContent =
                    String(h).padStart(2,'0') + ':' + String(m).padStart(2,'0') + ':' + String(s).padStart(2,'0');
            }}
            tick(); setInterval(tick, 1000);
        </script>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background:rgba(26,26,46,0.6); border:1px dashed rgba(124,58,237,0.2);
             border-radius:14px; padding:40px; text-align:center; color:#334155;">
            <div style="font-size:2rem;">⏱️</div>
            <div style="margin-top:8px;">Timer is idle. Start a session to begin tracking.</div>
        </div>
        """, unsafe_allow_html=True)

if st.session_state.quick_log_msg:
    st.success(st.session_state.quick_log_msg)
    st.session_state.quick_log_msg = ""

st.markdown("<br>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 2 — ONE-CLICK QUICK LOG
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("#### 🚀 One-Click Log")

tab_study, tab_workout, tab_trade = st.tabs(["📚 Study", "🏋️ Workout", "📈 Trade"])

# ── Quick Study ───────────────────────────────────────────────────────────────
with tab_study:
    st.markdown("Click to instantly log a study session with default values:")
    cols = st.columns(3)
    for i, preset in enumerate(QUICK_STUDY_PRESETS):
        with cols[i % 3]:
            if st.button(preset["label"], key=f"qs_{i}", use_container_width=True):
                add_study_session(date.today(), preset["topic"], preset["tool"],
                                  preset["duration"], preset["difficulty"], "Quick log")
                st.success(f"✅ {preset['label']} logged!")
                st.rerun()

    # Clone last session
    if last_study:
        st.markdown("---")
        st.markdown(f"**🔁 Clone Last Session** — *{last_study.get('tool','?')} · {last_study.get('topic','?')} · {last_study.get('duration','?')} min*")
        if st.button("🔁 Clone & Log Now", key="clone_study"):
            add_study_session(date.today(),
                              last_study["topic"], last_study["tool"],
                              last_study["duration"], last_study["difficulty"],
                              "Cloned from last session")
            st.success(f"✅ Cloned: {last_study['tool']} — {last_study['topic']} ({last_study['duration']} min)")
            st.rerun()

# ── Quick Workout ─────────────────────────────────────────────────────────────
with tab_workout:
    st.markdown("Click to instantly log a workout with preset values:")
    cols = st.columns(3)
    for i, preset in enumerate(QUICK_WORKOUT_PRESETS):
        with cols[i % 3]:
            if st.button(preset["label"], key=f"qw_{i}", use_container_width=True):
                cal  = total_calories(preset["skipping_mins"], preset["dumbbell_sets"],
                                      preset["pushups"], preset["jogging_mins"])
                intn = workout_intensity_score(preset["skipping_mins"], preset["dumbbell_sets"],
                                              preset["pushups"], preset["jogging_mins"])
                add_workout(date.today(),
                            preset["skipping_mins"], preset["dumbbell_sets"],
                            preset["pushups"], preset["jogging_km"], preset["jogging_mins"],
                            cal, intn, "Quick log")
                st.success(f"✅ {preset['label']} logged! {cal} kcal | Intensity: {intn}/10")
                st.rerun()

    # Clone last workout
    if last_workout:
        st.markdown("---")
        st.markdown(f"**🔁 Clone Last Workout** — *Skip:{last_workout.get('skipping_mins',0)}min, "
                    f"DB:{last_workout.get('dumbbell_sets',0)} sets, "
                    f"Push:{last_workout.get('pushups',0)}, "
                    f"Jog:{last_workout.get('jogging_mins',0)}min*")
        if st.button("🔁 Clone & Log Now", key="clone_workout"):
            lw = last_workout
            cal  = total_calories(lw["skipping_mins"], lw["dumbbell_sets"],
                                   lw["pushups"], lw["jogging_mins"])
            intn = workout_intensity_score(lw["skipping_mins"], lw["dumbbell_sets"],
                                           lw["pushups"], lw["jogging_mins"])
            add_workout(date.today(),
                        lw["skipping_mins"], lw["dumbbell_sets"],
                        lw["pushups"], float(lw["jogging_km"]), lw["jogging_mins"],
                        cal, intn, "Cloned from last workout")
            st.success(f"✅ Last workout cloned! {cal} kcal")
            st.rerun()

# ── Quick Trade ───────────────────────────────────────────────────────────────
with tab_trade:
    st.markdown("Log a trade using current price estimates with one click:")

    qt1, qt2, qt3 = st.columns(3)
    ql_entry = qt1.number_input("Entry Price", value=2000.0, step=1.0, format="%.2f", key="ql_entry")
    ql_exit  = qt2.number_input("Exit Price",  value=2010.0, step=1.0, format="%.2f", key="ql_exit")
    ql_lots  = qt3.number_input("Lot Size",    value=0.10,   step=0.01, format="%.2f", key="ql_lots")

    cols = st.columns(3)
    for i, preset in enumerate(QUICK_TRADE_PRESETS):
        with cols[i]:
            if st.button(preset["label"], key=f"qt_{i}", use_container_width=True):
                pnl = calculate_pnl(preset["direction"], ql_entry, ql_exit, ql_lots)
                if preset["outcome"] == "Loss":
                    pnl = abs(pnl) * -1
                elif preset["outcome"] == "BE":
                    pnl = 0.0
                add_trade(date.today(), preset["direction"], ql_entry, ql_exit,
                          ql_lots, "Price Action", preset["outcome"], pnl, 2.0, "Quick log")
                sign = "+" if pnl >= 0 else ""
                st.success(f"✅ {preset['label']} logged! P&L: {sign}${pnl:.2f}")
                st.rerun()

    # Clone last trade
    if last_trade:
        st.markdown("---")
        st.markdown(f"**🔁 Clone Last Trade** — *{last_trade.get('direction','?')} "
                    f"@ {last_trade.get('entry_price','?')} → {last_trade.get('exit_price','?')} "
                    f"| {last_trade.get('strategy','?')}*")
        if st.button("🔁 Clone Today", key="clone_trade"):
            lt = last_trade
            pnl = calculate_pnl(lt["direction"], float(lt["entry_price"]),
                                 float(lt["exit_price"]), float(lt["lot_size"]))
            add_trade(date.today(), lt["direction"], float(lt["entry_price"]),
                      float(lt["exit_price"]), float(lt["lot_size"]),
                      lt["strategy"], lt["outcome"], pnl, float(lt["rr_ratio"]),
                      "Cloned from last trade")
            st.success(f"✅ Last trade cloned!")
            st.rerun()

st.markdown("<br>", unsafe_allow_html=True)

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 3 — LOAD SCHEDULE TEMPLATE
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("#### 📋 Schedule Templates")

with st.expander("📋 Load a Schedule Template for Today", expanded=False):
    sel_template = st.selectbox("Choose Template", list(SCHEDULE_TEMPLATES.keys()))
    template_tasks = SCHEDULE_TEMPLATES[sel_template]

    # Preview
    preview_df = pd.DataFrame(template_tasks)
    st.dataframe(preview_df[["task_name","category","start_time","duration"]],
                 use_container_width=True, hide_index=True)

    tc1, tc2 = st.columns(2)
    with tc1:
        tgt_date = st.date_input("Load for date", value=date.today(), key="tpl_date")
    with tc2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📥 Load Template", use_container_width=True):
            for task in template_tasks:
                add_task(tgt_date, task["task_name"], task["category"],
                         task["start_time"], task["duration"], task["notes"])
            st.success(f"✅ {len(template_tasks)} tasks loaded from '{sel_template}'!")
            st.rerun()

# ════════════════════════════════════════════════════════════════════════════════
# SECTION 4 — RECENT ACTIVITY FEED
# ════════════════════════════════════════════════════════════════════════════════
st.markdown("#### 📰 Recent Activity Feed")

feed_items = []
if not study_df.empty:
    for _, r in study_df.sort_values("session_date", ascending=False).head(3).iterrows():
        feed_items.append({"icon": "📚", "text": f"{r['tool']} — {r['topic']} ({r['duration']} min)",
                            "date": r["session_date"], "color": "#06B6D4"})
if not trades_df.empty:
    for _, r in trades_df.sort_values("trade_date", ascending=False).head(3).iterrows():
        col = "#10B981" if r["outcome"] == "Win" else "#EF4444" if r["outcome"] == "Loss" else "#F59E0B"
        sign = "+" if float(r["pnl"]) >= 0 else ""
        feed_items.append({"icon": "📈", "text": f"{r['direction']} XAUUSD | {r['outcome']} | {sign}${float(r['pnl']):.2f}",
                            "date": r["trade_date"], "color": col})
if not workouts_df.empty:
    for _, r in workouts_df.sort_values("workout_date", ascending=False).head(3).iterrows():
        feed_items.append({"icon": "🏋️", "text": f"Workout — {int(r['calories_burned'])} kcal burned | Intensity: {r['intensity_score']}/10",
                            "date": r["workout_date"], "color": "#F59E0B"})

if feed_items:
    feed_items.sort(key=lambda x: str(x["date"]), reverse=True)
    for item in feed_items[:6]:
        st.markdown(f"""
        <div style="display:flex; align-items:center; gap:12px; padding:8px 14px;
             background:rgba(26,26,46,0.6); border-radius:8px; margin-bottom:6px;
             border-left:3px solid {item['color']};">
            <span style="font-size:1.1rem;">{item['icon']}</span>
            <div>
                <div style="font-size:0.88rem; color:#E2E8F0;">{item['text']}</div>
                <div style="font-size:0.72rem; color:#64748B;">{item['date']}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
else:
    st.info("No activity logged yet. Use the quick-log buttons above to get started!")
