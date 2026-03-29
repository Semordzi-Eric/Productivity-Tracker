"""
utils/smart_defaults.py
-----------------------
Predictive input, time-based suggestions, auto-fill helpers, and schedule templates.
"""

from datetime import datetime, date, timedelta
import pandas as pd


# ── Time helpers ──────────────────────────────────────────────────────────────

def current_time_slot(step_minutes: int = 15) -> str:
    """Return current time rounded down to nearest step, as HH:MM."""
    now = datetime.now()
    m = (now.minute // step_minutes) * step_minutes
    return f"{now.hour:02d}:{m:02d}"


def get_time_based_prompt() -> tuple[str, str]:
    """Return (emoji_message, css_class) based on current hour."""
    h = datetime.now().hour
    if h == 19:
        return "🕖 7 PM — Perfect time to open your study materials!", "tip"
    elif h == 20:
        return "🕗 8 PM — Review your trading setups for tomorrow.", "tip"
    elif h == 21:
        return "🕘 9 PM — Time to hit the workout! Don't skip it.", "warning"
    elif h == 22:
        return "🕙 10 PM — Final stretch. Review today's progress.", "info"
    elif h == 23:
        return "🕚 11 PM — Wind down and get ready for sleep.", "info"
    else:
        return f"⚡ {datetime.now().strftime('%H:%M')} — Stay consistent, every session counts!", "tip"


def get_suggested_category() -> str:
    """Suggest activity category based on current time."""
    h = datetime.now().hour
    if 19 <= h < 20:
        return "Data Analysis"
    elif 20 <= h < 21:
        return "Trading"
    elif 21 <= h < 22:
        return "Workout"
    else:
        return "Rest"


# ── Frequent / Recent activity helpers ───────────────────────────────────────

def get_frequent_topics(study_df: pd.DataFrame, tool: str = None, n: int = 5) -> list:
    """Return most frequently logged study topics, optionally filtered by tool."""
    if study_df.empty:
        return []
    df = study_df.copy()
    if tool:
        df = df[df["tool"] == tool]
    return df["topic"].value_counts().head(n).index.tolist()


def get_recent_topics(study_df: pd.DataFrame, n: int = 5) -> list:
    """Return the n most recently used study topics."""
    if study_df.empty:
        return []
    return study_df.sort_values("session_date", ascending=False)["topic"].head(n).tolist()


def predict_study_duration(study_df: pd.DataFrame, tool: str) -> int:
    """Predict typical study duration (minutes) for a tool using historical median."""
    if study_df.empty:
        return 60
    t = study_df[study_df["tool"] == tool]
    if t.empty:
        return 60
    return int(t["duration"].median())


def get_last_study_session(study_df: pd.DataFrame) -> dict | None:
    if study_df.empty:
        return None
    return study_df.sort_values("session_date", ascending=False).iloc[0].to_dict()


def get_last_workout(workouts_df: pd.DataFrame) -> dict | None:
    if workouts_df.empty:
        return None
    return workouts_df.sort_values("workout_date", ascending=False).iloc[0].to_dict()


def get_last_trade(trades_df: pd.DataFrame) -> dict | None:
    if trades_df.empty:
        return None
    return trades_df.sort_values("trade_date", ascending=False).iloc[0].to_dict()


def get_common_strategies(trades_df: pd.DataFrame, n: int = 5) -> list:
    if trades_df.empty:
        return []
    return trades_df["strategy"].value_counts().head(n).index.tolist()


# ── Outlier detection ─────────────────────────────────────────────────────────

def flag_outliers(df: pd.DataFrame, col: str, multiplier: float = 3.0) -> pd.Series:
    """Return a boolean Series marking statistical outliers in a column."""
    if df.empty or col not in df.columns:
        return pd.Series([False] * len(df), index=df.index)
    std = df[col].std()
    if std == 0 or pd.isna(std):
        return pd.Series([False] * len(df), index=df.index)
    return (df[col] - df[col].mean()).abs() > multiplier * std


# ── Schedule templates ────────────────────────────────────────────────────────

SCHEDULE_TEMPLATES = {
    "🗓️ Standard Weekday": [
        {"task_name": "Study Data Analysis",  "category": "Data Analysis", "start_time": "19:00", "duration": 60, "notes": ""},
        {"task_name": "Review Forex Setups",  "category": "Trading",       "start_time": "20:00", "duration": 45, "notes": ""},
        {"task_name": "Evening Workout",      "category": "Workout",       "start_time": "20:45", "duration": 45, "notes": ""},
        {"task_name": "Trade Journal Review", "category": "Trading",       "start_time": "21:30", "duration": 30, "notes": ""},
        {"task_name": "Rest & Recovery",      "category": "Rest",          "start_time": "22:00", "duration": 60, "notes": ""},
    ],
    "💪 Workout Focus": [
        {"task_name": "Quick Study Sprint",   "category": "Data Analysis", "start_time": "19:00", "duration": 45, "notes": ""},
        {"task_name": "Full Workout Session", "category": "Workout",       "start_time": "19:45", "duration": 75, "notes": ""},
        {"task_name": "Stretch & Cool Down",  "category": "Rest",          "start_time": "21:00", "duration": 30, "notes": ""},
        {"task_name": "Trading Review",       "category": "Trading",       "start_time": "21:30", "duration": 30, "notes": ""},
        {"task_name": "Reading / Research",   "category": "Data Analysis", "start_time": "22:00", "duration": 60, "notes": ""},
    ],
    "📊 Deep Study Day": [
        {"task_name": "Python / SQL Deep Dive","category": "Data Analysis","start_time": "19:00", "duration": 90, "notes": ""},
        {"task_name": "Power BI Practice",    "category": "Data Analysis", "start_time": "20:30", "duration": 60, "notes": ""},
        {"task_name": "Light Workout",        "category": "Workout",       "start_time": "21:30", "duration": 30, "notes": ""},
        {"task_name": "Wind Down",            "category": "Rest",          "start_time": "22:00", "duration": 60, "notes": ""},
    ],
    "😴 Light / Rest Day": [
        {"task_name": "Light Reading",        "category": "Data Analysis", "start_time": "19:00", "duration": 30, "notes": ""},
        {"task_name": "Stretching",           "category": "Workout",       "start_time": "19:30", "duration": 20, "notes": ""},
        {"task_name": "Casual Review",        "category": "Trading",       "start_time": "20:00", "duration": 30, "notes": ""},
        {"task_name": "Rest",                 "category": "Rest",          "start_time": "20:30", "duration": 150,"notes": ""},
    ],
}


# ── Automation rules ──────────────────────────────────────────────────────────

def evaluate_automation_rules(tasks_df: pd.DataFrame, study_df: pd.DataFrame,
                               workouts_df: pd.DataFrame, trades_df: pd.DataFrame) -> list[dict]:
    """
    Evaluate time-based + data-based automation rules.
    Returns a list of {type, message, action} dicts.
    """
    rules = []
    now = datetime.now()
    h = now.hour
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    # Rule 1: Suggest study session at 7 PM
    if h == 19:
        study_today = study_df[study_df["session_date"] == str(today)] if not study_df.empty else pd.DataFrame()
        if study_today.empty:
            rules.append({"type": "study", "message": "📚 7 PM — No study session logged yet today. Want to start one?",
                           "action": "quick_study"})

    # Rule 2: Remind about workout if 9 PM and no workout today
    if h >= 21:
        wo_today = (workouts_df[workouts_df["workout_date"] == str(today)]
                    if not workouts_df.empty else pd.DataFrame())
        if wo_today.empty:
            rules.append({"type": "workout", "message": "🏋️ 9 PM — You haven't logged a workout today!",
                           "action": "quick_workout"})

    # Rule 3: Low study hours this week
    if not study_df.empty:
        study_df_copy = study_df.copy()
        study_df_copy["session_date"] = pd.to_datetime(study_df_copy["session_date"])
        week_hours = study_df_copy[study_df_copy["session_date"] >= str(week_start)]["duration"].sum() / 60
        if week_hours < 5 and h >= 20:
            rules.append({"type": "study",
                           "message": f"📉 Only {week_hours:.1f}h studied this week. Goal: 10h. Keep pushing!",
                           "action": None})

    # Rule 4: Jogging target
    if not workouts_df.empty:
        wo_df_copy = workouts_df.copy()
        wo_df_copy["workout_date"] = pd.to_datetime(wo_df_copy["workout_date"])
        jog_days = int((wo_df_copy[wo_df_copy["workout_date"] >= str(week_start)]["jogging_mins"] > 0).sum())
        if jog_days < 2 and today.weekday() >= 3:  # Thursday or later
            rules.append({"type": "fitness",
                           "message": f"🏃 Only {jog_days} jog session(s) this week. Aim for 2! Add one tonight.",
                           "action": "quick_workout"})

    # Rule 5: No tasks planned today
    if tasks_df.empty and h < 22:
        rules.append({"type": "planner",
                       "message": "📋 No tasks planned for today. Load a schedule template to get started!",
                       "action": "load_template"})

    return rules


# ── Quick log presets ─────────────────────────────────────────────────────────

QUICK_STUDY_PRESETS = [
    {"label": "🐍 Python — 30 min", "tool": "Python", "topic": "Python Practice", "duration": 30, "difficulty": "Intermediate"},
    {"label": "🐍 Python — 1 hour", "tool": "Python", "topic": "Python Deep Dive", "duration": 60, "difficulty": "Intermediate"},
    {"label": "🗄️ SQL — 30 min",   "tool": "SQL",    "topic": "SQL Queries",     "duration": 30, "difficulty": "Intermediate"},
    {"label": "🗄️ SQL — 1 hour",   "tool": "SQL",    "topic": "SQL Practice",    "duration": 60, "difficulty": "Intermediate"},
    {"label": "📗 Excel — 30 min",  "tool": "Excel",  "topic": "Excel Functions", "duration": 30, "difficulty": "Beginner"},
    {"label": "📊 Power BI — 1hr",  "tool": "Power BI","topic": "Dashboard Build","duration": 60, "difficulty": "Intermediate"},
]

QUICK_WORKOUT_PRESETS = [
    {"label": "💪 Full Routine",     "skipping_mins": 15, "dumbbell_sets": 8, "pushups": 30, "jogging_mins": 20, "jogging_km": 3.0},
    {"label": "🪢 Skipping Only",    "skipping_mins": 20, "dumbbell_sets": 0, "pushups": 0,  "jogging_mins": 0,  "jogging_km": 0.0},
    {"label": "🏃 Jog + Stretch",    "skipping_mins": 0,  "dumbbell_sets": 0, "pushups": 0,  "jogging_mins": 30, "jogging_km": 4.0},
    {"label": "💪 Strength Only",    "skipping_mins": 0,  "dumbbell_sets": 10,"pushups": 50, "jogging_mins": 0,  "jogging_km": 0.0},
    {"label": "😴 Light Movement",   "skipping_mins": 5,  "dumbbell_sets": 3, "pushups": 15, "jogging_mins": 10, "jogging_km": 1.5},
]

QUICK_TRADE_PRESETS = [
    {"label": "✅ Quick Win",  "direction": "Buy",  "outcome": "Win",  "pnl_sign": 1},
    {"label": "❌ Quick Loss", "direction": "Sell", "outcome": "Loss", "pnl_sign": -1},
    {"label": "➡️ Break Even", "direction": "Buy",  "outcome": "BE",   "pnl_sign": 0},
]
