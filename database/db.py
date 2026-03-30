"""
database/db.py
--------------
SQLite database initialization and CRUD helpers for the Performance Tracker app.
All data is persisted in 'tracker.db' in the project root directory.
"""

import sqlite3
import os
import pandas as pd
from datetime import date, datetime
from pathlib import Path

# ── Path resolution ──────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "tracker.db"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set to Row."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


# ── Schema initialization ─────────────────────────────────────────────────────

def init_db():
    """Create all tables if they don't exist."""
    with get_connection() as conn:
        conn.executescript("""
        -- Daily planner tasks
        CREATE TABLE IF NOT EXISTS daily_tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            task_date   TEXT    NOT NULL,
            task_name   TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            start_time  TEXT    NOT NULL,
            duration    INTEGER NOT NULL,  -- minutes
            completed   INTEGER DEFAULT 0, -- 0=No, 1=Yes
            notes       TEXT    DEFAULT ''
        );

        -- Data analysis study sessions
        CREATE TABLE IF NOT EXISTS study_sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_date TEXT   NOT NULL,
            topic       TEXT    NOT NULL,
            tool        TEXT    NOT NULL,
            duration    INTEGER NOT NULL,  -- minutes
            difficulty  TEXT    NOT NULL,
            notes       TEXT    DEFAULT ''
        );

        -- Forex trading journal (XAUUSD)
        CREATE TABLE IF NOT EXISTS trades (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_date      TEXT    NOT NULL,
            direction       TEXT    NOT NULL,  -- Buy / Sell
            entry_price     REAL    NOT NULL,
            exit_price      REAL    NOT NULL,
            lot_size        REAL    NOT NULL,
            strategy        TEXT    NOT NULL,
            outcome         TEXT    NOT NULL,  -- Win / Loss / BE
            pnl             REAL    NOT NULL,
            rr_ratio        REAL    DEFAULT 0.0,
            notes           TEXT    DEFAULT ''
        );

        -- Fitness / workout logs
        CREATE TABLE IF NOT EXISTS workouts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            workout_date    TEXT    NOT NULL,
            skipping_mins   INTEGER DEFAULT 0,
            dumbbell_sets   INTEGER DEFAULT 0,
            pushups         INTEGER DEFAULT 0,
            jogging_km      REAL    DEFAULT 0.0,
            jogging_mins    INTEGER DEFAULT 0,
            calories_burned REAL    DEFAULT 0.0,
            intensity_score REAL    DEFAULT 0.0,
            notes           TEXT    DEFAULT ''
        );

        -- Body metrics
        CREATE TABLE IF NOT EXISTS body_metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_date TEXT    NOT NULL UNIQUE,
            weight_kg   REAL    DEFAULT 0.0,
            waist_cm    REAL    DEFAULT 0.0
        );

        -- Weekly goals
        CREATE TABLE IF NOT EXISTS weekly_goals (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            week_start      TEXT    NOT NULL UNIQUE,
            study_hours     REAL    DEFAULT 0.0,
            trades_target   INTEGER DEFAULT 0,
            workouts_target INTEGER DEFAULT 0
        );
        """)
    return True


# ── Daily Tasks ───────────────────────────────────────────────────────────────

def add_task(task_date, task_name, category, start_time, duration, notes=""):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO daily_tasks (task_date, task_name, category, start_time, duration, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (str(task_date), task_name, category, start_time, int(duration), notes)
        )


def get_tasks_by_date(task_date) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM daily_tasks WHERE task_date = ? ORDER BY start_time",
            conn, params=(str(task_date),)
        )
    return df


def toggle_task_complete(task_id: int, completed: bool):
    with get_connection() as conn:
        conn.execute(
            "UPDATE daily_tasks SET completed = ? WHERE id = ?",
            (1 if completed else 0, task_id)
        )


def delete_task(task_id: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM daily_tasks WHERE id = ?", (task_id,))


def get_all_tasks() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM daily_tasks ORDER BY task_date DESC, start_time", conn)
    return df


# ── Study Sessions ────────────────────────────────────────────────────────────

def add_study_session(session_date, topic, tool, duration, difficulty, notes=""):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO study_sessions (session_date, topic, tool, duration, difficulty, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (str(session_date), topic, tool, int(duration), difficulty, notes)
        )


def get_all_study_sessions() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM study_sessions ORDER BY session_date DESC", conn)
    return df


def get_study_sessions_since(since_date) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM study_sessions WHERE session_date >= ? ORDER BY session_date",
            conn, params=(str(since_date),)
        )
    return df


def delete_study_session(sid: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM study_sessions WHERE id = ?", (sid,))


# ── Trades ────────────────────────────────────────────────────────────────────

def add_trade(trade_date, direction, entry_price, exit_price, lot_size,
              strategy, outcome, pnl, rr_ratio, notes=""):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO trades (trade_date, direction, entry_price, exit_price, lot_size, "
            "strategy, outcome, pnl, rr_ratio, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (str(trade_date), direction, float(entry_price), float(exit_price),
             float(lot_size), strategy, outcome, float(pnl), float(rr_ratio), notes)
        )


def get_all_trades() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM trades ORDER BY trade_date DESC", conn)
    return df


def get_trades_since(since_date) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM trades WHERE trade_date >= ? ORDER BY trade_date",
            conn, params=(str(since_date),)
        )
    return df


def delete_trade(tid: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM trades WHERE id = ?", (tid,))


def add_workout(workout_date, skipping_mins, dumbbell_sets, pushups,
                jogging_km, jogging_mins, calories_burned, intensity_score, notes=""):
    with get_connection() as conn:
        # Explicit check to allow one log per day since UNIQUE constraint is missing
        row = conn.execute("SELECT id FROM workouts WHERE workout_date = ?", (str(workout_date),)).fetchone()
        
        if row:
            conn.execute(
                "UPDATE workouts SET skipping_mins=?, dumbbell_sets=?, pushups=?, "
                "jogging_km=?, jogging_mins=?, calories_burned=?, intensity_score=?, notes=? "
                "WHERE id=?",
                (int(skipping_mins), int(dumbbell_sets), int(pushups),
                 float(jogging_km), int(jogging_mins), float(calories_burned),
                 float(intensity_score), notes, row["id"])
            )
        else:
            conn.execute(
                "INSERT INTO workouts "
                "(workout_date, skipping_mins, dumbbell_sets, pushups, jogging_km, "
                "jogging_mins, calories_burned, intensity_score, notes) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (str(workout_date), int(skipping_mins), int(dumbbell_sets), int(pushups),
                 float(jogging_km), int(jogging_mins), float(calories_burned),
                 float(intensity_score), notes)
            )


def get_all_workouts() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM workouts ORDER BY workout_date DESC", conn)
    return df


def get_workouts_since(since_date) -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT * FROM workouts WHERE workout_date >= ? ORDER BY workout_date",
            conn, params=(str(since_date),)
        )
    return df


def delete_workout(wid: int):
    with get_connection() as conn:
        conn.execute("DELETE FROM workouts WHERE id = ?", (wid,))


# ── Body Metrics ──────────────────────────────────────────────────────────────

def upsert_body_metric(metric_date, weight_kg, waist_cm):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO body_metrics (metric_date, weight_kg, waist_cm) VALUES (?, ?, ?) "
            "ON CONFLICT(metric_date) DO UPDATE SET weight_kg=excluded.weight_kg, waist_cm=excluded.waist_cm",
            (str(metric_date), float(weight_kg), float(waist_cm))
        )


def get_all_body_metrics() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM body_metrics ORDER BY metric_date DESC", conn)
    return df


# ── Weekly Goals ──────────────────────────────────────────────────────────────

def upsert_weekly_goals(week_start, study_hours, trades_target, workouts_target):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO weekly_goals (week_start, study_hours, trades_target, workouts_target) "
            "VALUES (?, ?, ?, ?) ON CONFLICT(week_start) DO UPDATE SET "
            "study_hours=excluded.study_hours, trades_target=excluded.trades_target, "
            "workouts_target=excluded.workouts_target",
            (str(week_start), float(study_hours), int(trades_target), int(workouts_target))
        )


def get_weekly_goals(week_start) -> dict:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM weekly_goals WHERE week_start = ?", (str(week_start),)
        ).fetchone()
    if row:
        return dict(row)
    return {"study_hours": 10.0, "trades_target": 10, "workouts_target": 4}
