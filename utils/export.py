"""
utils/export.py
---------------
CSV and PDF export helpers for Reports & Insights page.
"""

import io
import pandas as pd


def df_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Return a DataFrame as UTF-8 CSV bytes for st.download_button."""
    return df.to_csv(index=False).encode("utf-8")


def build_weekly_report_csv(tasks_df, study_df, trades_df, workouts_df,
                             week_label: str) -> bytes:
    """Bundle a weekly summary into a single CSV with section headers."""
    buffer = io.StringIO()

    buffer.write(f"# Performance Tracker — Weekly Report: {week_label}\n\n")

    buffer.write("## Daily Tasks\n")
    if not tasks_df.empty:
        tasks_df.to_csv(buffer, index=False)
    else:
        buffer.write("No tasks recorded.\n")

    buffer.write("\n## Study Sessions\n")
    if not study_df.empty:
        study_df.to_csv(buffer, index=False)
    else:
        buffer.write("No study sessions recorded.\n")

    buffer.write("\n## Trades\n")
    if not trades_df.empty:
        trades_df.to_csv(buffer, index=False)
    else:
        buffer.write("No trades recorded.\n")

    buffer.write("\n## Workouts\n")
    if not workouts_df.empty:
        workouts_df.to_csv(buffer, index=False)
    else:
        buffer.write("No workouts recorded.\n")

    return buffer.getvalue().encode("utf-8")
