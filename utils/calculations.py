"""
utils/calculations.py
---------------------
Pure-function helpers for scoring, estimates, and analytics.
"""

import pandas as pd
import numpy as np
from datetime import date, timedelta


# ── Productivity ──────────────────────────────────────────────────────────────

def productivity_score(tasks_df: pd.DataFrame) -> float:
    """Return completion percentage for a set of tasks (0–100)."""
    if tasks_df.empty:
        return 0.0
    total = len(tasks_df)
    done = tasks_df["completed"].sum()
    return round((done / total) * 100, 1)


def weighted_productivity_score(tasks_df: pd.DataFrame) -> float:
    """Weight completion by task duration for a more accurate score."""
    if tasks_df.empty:
        return 0.0
    total_mins = tasks_df["duration"].sum()
    done_mins = tasks_df.loc[tasks_df["completed"] == 1, "duration"].sum()
    if total_mins == 0:
        return 0.0
    return round((done_mins / total_mins) * 100, 1)


# ── Streak ────────────────────────────────────────────────────────────────────

def compute_streak(dates: list) -> int:
    """
    Given a list of date strings (YYYY-MM-DD) where activity occurred,
    return the current consecutive-day streak ending today (or yesterday).
    """
    if not dates:
        return 0
    unique_dates = sorted(set(pd.to_datetime(d).date() for d in dates), reverse=True)
    today = date.today()
    streak = 0
    current = today
    for d in unique_dates:
        if d == current or d == current - timedelta(days=1):
            streak += 1
            current = d - timedelta(days=1)
        elif d < current - timedelta(days=1):
            break
    return streak


# ── Calorie Estimates ─────────────────────────────────────────────────────────
# MET-based estimates for a ~75 kg person (adjustable)
BODY_WEIGHT_KG = 75

MET_VALUES = {
    "skipping":   11.8,   # jump rope moderate
    "dumbbell":    3.5,   # weight training
    "pushups":     3.8,   # calisthenics
    "jogging":     7.0,   # jogging ~8 km/h
}


def calories_from_skipping(minutes: float, weight_kg: float = BODY_WEIGHT_KG) -> float:
    return round(MET_VALUES["skipping"] * weight_kg * (minutes / 60), 1)


def calories_from_dumbbell(sets: int, weight_kg: float = BODY_WEIGHT_KG) -> float:
    # Estimate ~3 min per set
    minutes = sets * 3
    return round(MET_VALUES["dumbbell"] * weight_kg * (minutes / 60), 1)


def calories_from_pushups(count: int, weight_kg: float = BODY_WEIGHT_KG) -> float:
    # Estimate ~1 min per 20 pushups
    minutes = count / 20
    return round(MET_VALUES["pushups"] * weight_kg * (minutes / 60), 1)


def calories_from_jogging(minutes: float, weight_kg: float = BODY_WEIGHT_KG) -> float:
    return round(MET_VALUES["jogging"] * weight_kg * (minutes / 60), 1)


def total_calories(skipping_mins, dumbbell_sets, pushups, jogging_mins,
                   weight_kg=BODY_WEIGHT_KG) -> float:
    return (
        calories_from_skipping(skipping_mins, weight_kg)
        + calories_from_dumbbell(dumbbell_sets, weight_kg)
        + calories_from_pushups(pushups, weight_kg)
        + calories_from_jogging(jogging_mins, weight_kg)
    )


def workout_intensity_score(skipping_mins, dumbbell_sets, pushups, jogging_mins) -> float:
    """
    Simple 0–10 intensity score based on weighted activity volume.
    Tuned so a moderate session ~= 5.
    """
    score = (
        skipping_mins * 0.15
        + dumbbell_sets * 0.4
        + pushups * 0.03
        + jogging_mins * 0.1
    )
    return round(min(score, 10.0), 1)


# ── Trading Metrics ───────────────────────────────────────────────────────────

def calculate_pnl(direction: str, entry: float, exit_price: float, lot_size: float) -> float:
    """
    XAUUSD: 1 lot = 100 oz. PnL in USD.
    """
    if direction.lower() == "buy":
        pips = exit_price - entry
    else:
        pips = entry - exit_price
    return round(pips * lot_size * 100, 2)


def calculate_rr(direction: str, entry: float, exit_price: float,
                 stop_loss: float = None) -> float:
    """Basic R:R if stop_loss provided."""
    if stop_loss is None:
        return 0.0
    risk = abs(entry - stop_loss)
    reward = abs(exit_price - entry)
    if risk == 0:
        return 0.0
    return round(reward / risk, 2)


def win_rate(trades_df: pd.DataFrame) -> float:
    if trades_df.empty:
        return 0.0
    wins = (trades_df["outcome"] == "Win").sum()
    return round((wins / len(trades_df)) * 100, 1)


def equity_curve(trades_df: pd.DataFrame) -> pd.Series:
    """Cumulative PnL series."""
    if trades_df.empty:
        return pd.Series([], dtype=float)
    return trades_df.sort_values("trade_date")["pnl"].cumsum()


# ── Study / Skill ─────────────────────────────────────────────────────────────

SKILL_LEVELS = [
    (0,   "Beginner"),
    (10,  "Novice"),
    (25,  "Intermediate"),
    (50,  "Advanced"),
    (100, "Expert"),
]


def skill_level(total_hours: float) -> str:
    """Map cumulative study hours to a skill level label."""
    for threshold, label in reversed(SKILL_LEVELS):
        if total_hours >= threshold:
            return label
    return "Beginner"


def study_weekly_consistency(sessions_df: pd.DataFrame) -> pd.DataFrame:
    """
    Return a DataFrame with ISO-week and total hours studied per week.
    """
    if sessions_df.empty:
        return pd.DataFrame(columns=["week", "hours"])
    df = sessions_df.copy()
    df["session_date"] = pd.to_datetime(df["session_date"])
    df["week"] = df["session_date"].dt.strftime("W%W %Y")
    weekly = df.groupby("week")["duration"].sum().reset_index()
    weekly["hours"] = weekly["duration"] / 60
    return weekly[["week", "hours"]]


# ── Dashboard Insights ────────────────────────────────────────────────────────

def generate_insights(tasks_df, study_df, trades_df, workouts_df) -> list[str]:
    """
    Rule-based motivational insights. Returns a list of strings.
    """
    insights = []
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    # Productivity check
    if not tasks_df.empty:
        score = weighted_productivity_score(tasks_df[tasks_df["task_date"] == str(today)])
        if score < 50:
            insights.append("⚠️ Your task completion is below 50% today. Push through the evening!")
        elif score >= 80:
            insights.append("🔥 Excellent execution today — you completed most of your planned tasks!")

    # Study check
    if not study_df.empty:
        week_hours = study_df[study_df["session_date"] >= pd.to_datetime(week_start)]["duration"].sum() / 60
        if week_hours < 3:
            insights.append("📚 Less than 3 study hours this week. Time to open the books!")
        elif week_hours >= 8:
            insights.append("🎓 Outstanding study consistency this week — keep it up!")

    # Trading check
    if not trades_df.empty:
        week_trades = trades_df[trades_df["trade_date"] >= pd.to_datetime(week_start)]
        wr = win_rate(week_trades)
        if wr < 40 and len(week_trades) >= 3:
            insights.append("📉 Win rate below 40% this week. Review your setups before the next trade.")
        elif wr >= 60 and len(week_trades) >= 3:
            insights.append("📈 Great trading week — win rate above 60%!")

    # Fitness check
    if not workouts_df.empty:
        week_workouts = workouts_df[workouts_df["workout_date"] >= pd.to_datetime(week_start)]
        jog_days = (week_workouts["jogging_mins"] > 0).sum()
        if jog_days < 2:
            insights.append("🏃 You've jogged less than 2x this week. Aim for at least 2 jog sessions!")
        if len(week_workouts) == 0:
            insights.append("🏋️ No workouts logged this week yet. Get moving!")
    else:
        insights.append("🏋️ No workouts logged yet. Start tracking your fitness journey!")

    if not insights:
        insights.append("✅ Everything looks great! Stay consistent and keep pushing forward.")

    return insights
