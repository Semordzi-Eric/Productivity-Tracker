"""
utils/charts.py
---------------
Reusable Plotly chart builders with a consistent dark theme.
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

# ── Shared style ──────────────────────────────────────────────────────────────
PALETTE = {
    "primary":   "#7C3AED",
    "secondary": "#06B6D4",
    "success":   "#10B981",
    "warning":   "#F59E0B",
    "danger":    "#EF4444",
    "bg":        "#1A1A2E",
    "surface":   "#16213E",
    "text":      "#E2E8F0",
    "muted":     "#64748B",
}

LAYOUT_DEFAULTS = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color=PALETTE["text"], family="Inter, sans-serif"),
    margin=dict(l=20, r=20, t=40, b=20),
    hoverlabel=dict(bgcolor=PALETTE["surface"], font_color=PALETTE["text"]),
    xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)"),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.1)"),
)


def _apply_defaults(fig: go.Figure, title: str = "") -> go.Figure:
    fig.update_layout(title=dict(text=title, font_size=15, x=0.02), **LAYOUT_DEFAULTS)
    return fig


# ── Bar Charts ────────────────────────────────────────────────────────────────

def bar_chart(df: pd.DataFrame, x: str, y: str, title: str = "",
              color: str = None, color_map: dict = None) -> go.Figure:
    """Vertical bar chart."""
    if color and color_map:
        fig = px.bar(df, x=x, y=y, color=color, color_discrete_map=color_map)
    else:
        fig = go.Figure(go.Bar(
            x=df[x], y=df[y],
            marker=dict(
                color=df[y],
                colorscale=[[0, PALETTE["primary"]], [1, PALETTE["secondary"]]],
                showscale=False,
            ),
        ))
    return _apply_defaults(fig, title)


def horizontal_bar(labels: list, values: list, title: str = "") -> go.Figure:
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h",
        marker=dict(
            color=values,
            colorscale=[[0, PALETTE["primary"]], [1, PALETTE["secondary"]]],
        ),
    ))
    return _apply_defaults(fig, title)


# ── Line Charts ───────────────────────────────────────────────────────────────

def line_chart(df: pd.DataFrame, x: str, y: str | list,
               title: str = "", fill: bool = False) -> go.Figure:
    """Single or multi-line chart."""
    fig = go.Figure()
    cols = [y] if isinstance(y, str) else y
    colors = [PALETTE["primary"], PALETTE["secondary"], PALETTE["success"],
              PALETTE["warning"], PALETTE["danger"]]
    for i, col in enumerate(cols):
        fig.add_trace(go.Scatter(
            x=df[x], y=df[col], name=col, mode="lines+markers",
            line=dict(color=colors[i % len(colors)], width=2.5),
            fill="tozeroy" if fill else None,
            fillcolor=f"rgba(124,58,237,0.1)" if fill else None,
        ))
    return _apply_defaults(fig, title)


def equity_curve_chart(cumulative_pnl: pd.Series, dates: pd.Series) -> go.Figure:
    """Colored equity curve — green above 0, red below."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=cumulative_pnl,
        fill="tozeroy",
        line=dict(color=PALETTE["success"], width=2.5),
        fillcolor="rgba(16,185,129,0.12)",
        name="Equity",
    ))
    fig.add_hline(y=0, line_dash="dash", line_color=PALETTE["muted"], line_width=1)
    return _apply_defaults(fig, "📈 Equity Curve")


# ── Donut / Pie ───────────────────────────────────────────────────────────────

def donut_chart(labels: list, values: list, title: str = "") -> go.Figure:
    color_seq = [PALETTE["success"], PALETTE["danger"], PALETTE["warning"],
                 PALETTE["primary"], PALETTE["secondary"]]
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.55,
        marker=dict(colors=color_seq[:len(labels)]),
        textfont=dict(color=PALETTE["text"]),
    ))
    fig.update_traces(hoverinfo="label+percent+value")
    return _apply_defaults(fig, title)


# ── Gauge ─────────────────────────────────────────────────────────────────────

def gauge_chart(value: float, max_val: float, title: str = "",
                suffix: str = "%") -> go.Figure:
    pct = min(value / max_val, 1.0) if max_val else 0
    color = PALETTE["success"] if pct >= 0.7 else PALETTE["warning"] if pct >= 0.4 else PALETTE["danger"]
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number=dict(suffix=suffix, font=dict(color=PALETTE["text"], size=28)),
        gauge=dict(
            axis=dict(range=[0, max_val], tickcolor=PALETTE["muted"]),
            bar=dict(color=color, thickness=0.55),
            bgcolor="rgba(255,255,255,0.05)",
            borderwidth=0,
            steps=[
                dict(range=[0, max_val * 0.4], color="rgba(239,68,68,0.08)"),
                dict(range=[max_val * 0.4, max_val * 0.7], color="rgba(245,158,11,0.08)"),
                dict(range=[max_val * 0.7, max_val], color="rgba(16,185,129,0.08)"),
            ],
        ),
        title=dict(text=title, font=dict(color=PALETTE["muted"], size=13)),
    ))
    gauge_layout = {k: v for k, v in LAYOUT_DEFAULTS.items() if k != "margin"}
    fig.update_layout(**gauge_layout, height=200, margin=dict(l=20, r=20, t=20, b=10))
    return fig


# ── Heatmap ───────────────────────────────────────────────────────────────────

def weekly_heatmap(df: pd.DataFrame, value_col: str, date_col: str,
                   title: str = "") -> go.Figure:
    """7-day rolling heatmap of a numeric value."""
    if df.empty:
        fig = go.Figure()
        return _apply_defaults(fig, title)

    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df["day"] = df[date_col].dt.day_name()
    df["week"] = df[date_col].dt.strftime("W%W")

    pivot = df.pivot_table(index="day", columns="week", values=value_col,
                           aggfunc="sum", fill_value=0)
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday",
                 "Friday", "Saturday", "Sunday"]
    pivot = pivot.reindex([d for d in day_order if d in pivot.index])

    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        colorscale=[[0, PALETTE["surface"]], [0.5, PALETTE["primary"]], [1, PALETTE["secondary"]]],
        showscale=False,
    ))
    return _apply_defaults(fig, title)


# ── Scatter ───────────────────────────────────────────────────────────────────

def scatter_chart(df: pd.DataFrame, x: str, y: str,
                  color: str = None, title: str = "") -> go.Figure:
    if color:
        color_map = {
            "Win": PALETTE["success"],
            "Loss": PALETTE["danger"],
            "BE": PALETTE["warning"],
        }
        fig = px.scatter(df, x=x, y=y, color=color, color_discrete_map=color_map)
    else:
        fig = px.scatter(df, x=x, y=y,
                         color_discrete_sequence=[PALETTE["primary"]])
    return _apply_defaults(fig, title)


# ── Progress Bar (returns dict for st.progress) ───────────────────────────────

def progress_value(current: float, target: float) -> float:
    """Clamp to [0, 1] for st.progress."""
    if target == 0:
        return 0.0
    return min(current / target, 1.0)
