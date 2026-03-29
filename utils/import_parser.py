"""
utils/import_parser.py
-----------------------
CSV/Excel import parsers for MT4/MT5 trades, study sessions, and fitness logs.
All parsers return (DataFrame | None, error_message | None).
"""

import pandas as pd
import io
from datetime import datetime, date


# ── MT4 / MT5 Trade History ───────────────────────────────────────────────────

# Common column name variations from different MT4/MT5 export formats
_MT4_COL_HINTS = {
    "trade_date":   ["open time", "opentime", "date", "time"],
    "direction":    ["type", "direction", "side", "action"],
    "entry_price":  ["open price", "openprice", "entry", "open"],
    "exit_price":   ["close price", "closeprice", "exit", "close"],
    "lot_size":     ["lots", "lot", "volume", "size", "quantity"],
    "pnl":          ["profit", "pnl", "p&l", "net profit", "result", "gain"],
    "symbol":       ["symbol", "pair", "instrument", "asset"],
    "notes":        ["comment", "notes", "remarks"],
    "strategy":     ["strategy", "magic", "expert"],
}


def _find_col(df_cols: list, hints: list) -> str | None:
    """Return first column that fuzzy-matches any hint."""
    cols_lower = {c.lower().strip(): c for c in df_cols}
    for hint in hints:
        for cl, orig in cols_lower.items():
            if hint in cl:
                return orig
    return None


def parse_mt4_csv(file_obj) -> tuple[pd.DataFrame | None, str | None]:
    """
    Parse an MT4/MT5 or generic broker history CSV into standardised trade rows.
    Returns (df, None) on success or (None, error_string) on failure.
    """
    try:
        # Reset file pointer if possible
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)

        raw = pd.read_csv(file_obj, encoding="utf-8", on_bad_lines="skip")
        raw.columns = [c.strip() for c in raw.columns]

        mapped = {}
        for target, hints in _MT4_COL_HINTS.items():
            col = _find_col(raw.columns.tolist(), hints)
            if col:
                mapped[col] = target

        df = raw.rename(columns=mapped)

        # Minimum viable columns
        required = ["entry_price", "exit_price", "lot_size", "pnl"]
        missing = [r for r in required if r not in df.columns]
        if missing:
            return None, (
                f"Could not detect required columns: {missing}.\n"
                f"Detected columns: {df.columns.tolist()}"
            )

        # Normalize direction
        if "direction" in df.columns:
            df["direction"] = df["direction"].astype(str).str.strip()
            df.loc[df["direction"].isin(["0", "buy", "Buy", "BUY"]), "direction"] = "Buy"
            df.loc[df["direction"].isin(["1", "sell", "Sell", "SELL"]), "direction"] = "Sell"
            df.loc[~df["direction"].isin(["Buy", "Sell"]), "direction"] = "Buy"
        else:
            df["direction"] = "Buy"

        # Normalize date
        if "trade_date" in df.columns:
            df["trade_date"] = pd.to_datetime(
                df["trade_date"], errors="coerce"
            ).dt.strftime("%Y-%m-%d")
            df["trade_date"] = df["trade_date"].fillna(str(date.today()))
        else:
            df["trade_date"] = str(date.today())

        # Numeric coercion
        for col in ["entry_price", "exit_price", "lot_size", "pnl"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

        # Derived columns
        df["outcome"] = df["pnl"].apply(
            lambda x: "Win" if x > 0 else ("Loss" if x < 0 else "BE")
        )
        df["strategy"] = df.get("strategy", pd.Series(["Imported"] * len(df)))
        df["strategy"] = df["strategy"].fillna("Imported").astype(str)
        df["rr_ratio"] = 0.0
        df["notes"] = df.get("notes", pd.Series(["Imported from MT4/MT5"] * len(df)))
        df["notes"] = df["notes"].fillna("Imported from MT4/MT5").astype(str)

        # Filter to XAUUSD only if symbol column present
        if "symbol" in df.columns:
            xau = df[df["symbol"].astype(str).str.upper().str.contains(
                r"XAU|GOLD", na=False, regex=True
            )]
            if not xau.empty:
                df = xau.copy()

        keep = ["trade_date", "direction", "entry_price", "exit_price",
                "lot_size", "strategy", "outcome", "pnl", "rr_ratio", "notes"]
        df = df[[c for c in keep if c in df.columns]].reset_index(drop=True)

        # Drop rows with zero entry/exit
        df = df[(df["entry_price"] > 0) & (df["exit_price"] > 0)]

        return df, None

    except Exception as exc:
        return None, str(exc)


def parse_generic_csv_preview(file_obj) -> tuple[pd.DataFrame | None, str | None]:
    """Return raw CSV as DataFrame for manual column mapping."""
    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        df = pd.read_csv(file_obj, on_bad_lines="skip")
        return df, None
    except Exception as exc:
        return None, str(exc)


# ── Study Session Import ──────────────────────────────────────────────────────

def parse_study_csv(file_obj) -> tuple[pd.DataFrame | None, str | None]:
    """
    Parse a study log CSV into session rows.
    Flexible — tries to detect date, topic, tool, duration columns.
    """
    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        df = pd.read_csv(file_obj, on_bad_lines="skip")
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

        def find(keywords):
            for kw in keywords:
                for c in df.columns:
                    if kw in c:
                        return c
            return None

        # Date
        dc = find(["date", "day", "time"])
        if dc:
            df["session_date"] = pd.to_datetime(
                df[dc], errors="coerce"
            ).dt.strftime("%Y-%m-%d").fillna(str(date.today()))
        else:
            df["session_date"] = str(date.today())

        # Duration
        dur = find(["duration", "minute", "min"])
        hr  = find(["hour"])
        if dur:
            df["duration"] = pd.to_numeric(df[dur], errors="coerce").fillna(60).astype(int)
        elif hr:
            df["duration"] = (pd.to_numeric(df[hr], errors="coerce").fillna(1) * 60).astype(int)
        else:
            df["duration"] = 60

        # Tool / Subject
        tc = find(["tool", "subject", "language", "skill"])
        df["tool"] = df[tc].astype(str) if tc else "Python"

        # Topic
        topc = find(["topic", "title", "description", "lesson", "chapter"])
        df["topic"] = df[topc].astype(str) if topc else "Imported Session"

        # Difficulty
        dc2 = find(["difficulty", "level", "complexity"])
        df["difficulty"] = df[dc2].astype(str) if dc2 else "Intermediate"

        # Notes
        nc = find(["note", "comment", "remark"])
        df["notes"] = df[nc].astype(str) if nc else ""

        out = df[["session_date", "tool", "topic", "duration", "difficulty", "notes"]]
        return out.reset_index(drop=True), None

    except Exception as exc:
        return None, str(exc)


# ── Fitness / Workout Import ──────────────────────────────────────────────────

def parse_fitness_csv(file_obj) -> tuple[pd.DataFrame | None, str | None]:
    """
    Parse a fitness log CSV into workout rows.
    Expected (flexible) columns: date, skipping_mins, dumbbell_sets,
    pushups, jogging_mins, jogging_km, notes.
    """
    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        df = pd.read_csv(file_obj, on_bad_lines="skip")
        df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

        def find(keywords):
            for kw in keywords:
                for c in df.columns:
                    if kw in c:
                        return c
            return None

        def safe_num(keywords, default=0, dtype=int):
            c = find(keywords)
            if c:
                return pd.to_numeric(df[c], errors="coerce").fillna(default).astype(dtype)
            return pd.Series([default] * len(df), dtype=dtype)

        # Date
        dc = find(["date", "day"])
        if dc:
            df["workout_date"] = pd.to_datetime(
                df[dc], errors="coerce"
            ).dt.strftime("%Y-%m-%d").fillna(str(date.today()))
        else:
            df["workout_date"] = str(date.today())

        df["skipping_mins"] = safe_num(["skip"])
        df["dumbbell_sets"] = safe_num(["dumbbell", "dumb", "weight"])
        df["pushups"]       = safe_num(["pushup", "push"])
        df["jogging_mins"]  = safe_num(["jog", "run", "cardio"])
        df["jogging_km"]    = safe_num(["km", "distance"], dtype=float)

        nc = find(["note", "comment"])
        df["notes"] = df[nc].astype(str) if nc else ""

        out = df[["workout_date", "skipping_mins", "dumbbell_sets",
                   "pushups", "jogging_mins", "jogging_km", "notes"]]
        return out.reset_index(drop=True), None

    except Exception as exc:
        return None, str(exc)
