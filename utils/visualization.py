"""Reusable Plotly visualizations and UI rendering helpers for Raport Tracker."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.calculations import SEMESTER_ORDER, classify_grade

PRIMARY_BLUE = "#356AE6"
SECONDARY_BLUE = "#5B8DEF"
ACCENT_GREEN = "#22A06B"
STATUS_GOOD = "#16A36A"
STATUS_AVG = "#E6A23C"
STATUS_POOR = "#E05252"
NEUTRAL_GRAY = "#6B7280"


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent minimalist page header."""
    st.markdown(
        f"""
        <div class="page-header">
            <h1 class="page-title">{html.escape(title)}</h1>
            <p class="page-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(
    label: str,
    value: str,
    icon: str,
    context: str = "",
) -> None:
    """Render a clean SaaS-style summary metric card."""
    context_html = (
        f'<p class="metric-context">{html.escape(context)}</p>' if context else ""
    )
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-card-header">
                <p class="metric-label">{html.escape(label)}</p>
                <span class="metric-icon">{html.escape(icon)}</span>
            </div>
            <p class="metric-value">{html.escape(value)}</p>
            {context_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_status_badge_html(category: str) -> str:
    """Return HTML span for a grade category badge."""
    css_map = {
        "Bagus": "status-bagus",
        "Sedang": "status-sedang",
        "Jelek": "status-jelek",
    }
    cls = css_map.get(category, "status-neutral")
    return f'<span class="status-badge {cls}">{html.escape(category)}</span>'


def render_empty_state(title: str, description: str) -> None:
    """Render a helpful empty state card."""
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-state-title">{html.escape(title)}</div>
            <div>{html.escape(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def format_decimal(value: float | int | None, decimals: int = 2) -> str:
    """Format a number for display, returning em-dash when missing."""
    if value is None or (isinstance(value, float) and value != value):
        return "—"
    if float(value).is_integer() and decimals == 0:
        return str(int(value))
    return f"{float(value):.{decimals}f}"


def format_raw_or_dash(value: float | int | None) -> str:
    """Display raw integer/decimal grade or em-dash if missing."""
    if value is None or (isinstance(value, float) and value != value):
        return "—"
    num = float(value)
    return str(int(num)) if num.is_integer() else f"{num:.2f}"


def create_semester_progress_chart(
    sem_df: pd.DataFrame,
    show_values: bool = True,
    line_color: str = PRIMARY_BLUE,
    decimals: int = 2,
) -> go.Figure:
    """Create a Plotly line chart of semester averages (excluding empty semesters)."""
    valid_df = sem_df[sem_df["Rata-rata"].notna()].copy()

    fig = go.Figure()
    if not valid_df.empty:
        text_labels = [
            f"{val:.{decimals}f}" for val in valid_df["Rata-rata"]
        ] if show_values else None

        mode = "lines+markers+text" if show_values else "lines+markers"
        fig.add_trace(
            go.Scatter(
                x=valid_df["Semester Label"],
                y=valid_df["Rata-rata"],
                mode=mode,
                text=text_labels,
                textposition="top center",
                textfont=dict(size=12, color="#111827", family="Inter"),
                line=dict(color=line_color, width=3),
                marker=dict(
                    size=9,
                    color=line_color,
                    line=dict(color="#FFFFFF", width=2),
                ),
                hovertemplate="<b>%{x}</b><br>Rata-rata: %{y:.2f}<extra></extra>",
                name="Rata-rata Semester",
            )
        )

    fig.update_layout(
        margin=dict(l=16, r=16, t=24, b=16),
        height=340,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#374151", size=12),
        xaxis=dict(
            title="",
            showgrid=False,
            linecolor="#E5E7EB",
            tickfont=dict(size=12, color="#4B5563"),
        ),
        yaxis=dict(
            title="Rata-rata Nilai",
            range=[0, 105],
            dtick=20,
            gridcolor="#F3F4F6",
            zeroline=False,
            tickfont=dict(size=12, color="#4B5563"),
        ),
        hoverlabel=dict(bgcolor="#111827", font_color="#FFFFFF", font_family="Inter"),
        showlegend=False,
    )
    return fig


def create_subject_progress_chart(
    subject_name: str,
    subject_row: pd.Series,
    show_values: bool = True,
) -> go.Figure:
    """Create a Plotly line chart for a single subject across recorded semesters."""
    labels: list[str] = []
    values: list[float] = []

    for _, _, short_label, _ in SEMESTER_ORDER:
        val = subject_row.get(short_label)
        if val is not None and not (isinstance(val, float) and val != val):
            labels.append(short_label)
            values.append(float(val))

    fig = go.Figure()
    if labels:
        text_labels = [
            str(int(v)) if v.is_integer() else f"{v:.2f}" for v in values
        ] if show_values else None

        fig.add_trace(
            go.Scatter(
                x=labels,
                y=values,
                mode="lines+markers+text" if show_values else "lines+markers",
                text=text_labels,
                textposition="top center",
                textfont=dict(size=12, color="#111827", family="Inter"),
                line=dict(color=ACCENT_GREEN, width=3),
                marker=dict(
                    size=9,
                    color=ACCENT_GREEN,
                    line=dict(color="#FFFFFF", width=2),
                ),
                hovertemplate=f"<b>{html.escape(subject_name)}</b><br>%{{x}}: %{{y}}<extra></extra>",
                name=subject_name,
            )
        )

    fig.update_layout(
        margin=dict(l=16, r=16, t=24, b=16),
        height=320,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#374151", size=12),
        xaxis=dict(
            title="",
            showgrid=False,
            linecolor="#E5E7EB",
        ),
        yaxis=dict(
            title="Nilai",
            range=[0, 105],
            dtick=20,
            gridcolor="#F3F4F6",
            zeroline=False,
        ),
        hoverlabel=dict(bgcolor="#111827", font_color="#FFFFFF", font_family="Inter"),
        showlegend=False,
    )
    return fig


def create_subject_ranking_chart(
    subj_df: pd.DataFrame,
    thresholds: dict[str, Any],
) -> go.Figure:
    """Create a horizontal bar chart comparing average grades per subject."""
    valid_df = subj_df[subj_df["Rata-rata"].notna()].sort_values(
        by="Rata-rata", ascending=True
    )

    color_map = {
        "Bagus": STATUS_GOOD,
        "Sedang": STATUS_AVG,
        "Jelek": STATUS_POOR,
    }
    colors = [
        color_map.get(classify_grade(v, thresholds), PRIMARY_BLUE)
        for v in valid_df["Rata-rata"]
    ]

    fig = go.Figure()
    if not valid_df.empty:
        fig.add_trace(
            go.Bar(
                x=valid_df["Rata-rata"],
                y=valid_df["Mata Pelajaran"],
                orientation="h",
                marker=dict(color=colors, cornerradius=4),
                text=[f"{v:.2f}" for v in valid_df["Rata-rata"]],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Rata-rata: %{x:.2f}<extra></extra>",
            )
        )

    chart_height = max(320, len(valid_df) * 32 + 60)
    fig.update_layout(
        margin=dict(l=16, r=48, t=16, b=16),
        height=chart_height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#374151", size=12),
        xaxis=dict(
            title="Rata-rata Nilai",
            range=[0, 108],
            gridcolor="#F3F4F6",
            zeroline=False,
        ),
        yaxis=dict(
            title="",
            showgrid=False,
        ),
        hoverlabel=dict(bgcolor="#111827", font_color="#FFFFFF", font_family="Inter"),
        showlegend=False,
    )
    return fig
