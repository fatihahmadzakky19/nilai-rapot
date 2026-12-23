"""Dashboard page for Raport Tracker."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.calculations import (
    build_semester_summary_df,
    calculate_overall_average,
    classify_grade,
    count_recorded_semesters,
    get_academic_highlights,
    get_latest_recorded_semester,
    get_unique_subjects,
)
from utils.visualization import (
    PRIMARY_BLUE,
    create_semester_progress_chart,
    format_decimal,
    render_empty_state,
    render_metric_card,
    render_page_header,
    render_status_badge_html,
)


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render the main academic overview dashboard."""
    thresholds = app_settings.get("thresholds", {"bagus": 85, "sedang": 80})
    prefs = app_settings.get("display_preferences", {})
    decimals = int(prefs.get("decimal_places", 2))
    show_chart_values = bool(prefs.get("show_chart_values", True))
    compact_tables = bool(prefs.get("compact_tables", False))
    aliases = app_settings.get("subject_aliases", {})

    render_page_header(
        "Dashboard Akademik",
        "Ringkasan performa nilai raport dari Kelas 10 hingga Kelas 12.",
    )

    overall_avg = calculate_overall_average(grades)
    latest_sem = get_latest_recorded_semester(grades)
    recorded_sems = count_recorded_semesters(grades)
    unique_subjects = get_unique_subjects(grades, aliases=aliases)

    # A. Summary Cards
    col1, col2, col3, col4 = st.columns(4, gap="medium")

    with col1:
        overall_cat = classify_grade(overall_avg, thresholds)
        render_metric_card(
            label="Rata-rata Keseluruhan",
            value=format_decimal(overall_avg, decimals),
            icon="🎯",
            context=f"Kategori: {overall_cat}" if overall_avg is not None else "Belum ada nilai",
        )

    with col2:
        latest_val = format_decimal(latest_sem["average"], decimals) if latest_sem else "—"
        latest_ctx = (
            f"{latest_sem['short_label']} ({latest_sem['subject_count']} mapel)"
            if latest_sem
            else "Belum ada semester terisi"
        )
        render_metric_card(
            label="Rata-rata Semester Terakhir",
            value=latest_val,
            icon="📈",
            context=latest_ctx,
        )

    with col3:
        render_metric_card(
            label="Total Semester Tercatat",
            value=f"{recorded_sems}",
            icon="🗓️",
            context="Dari 6 semester (Kelas 10–12)",
        )

    with col4:
        render_metric_card(
            label="Total Mata Pelajaran",
            value=f"{len(unique_subjects)}",
            icon="📚",
            context="Mata pelajaran unik tercatat",
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    sem_df = build_semester_summary_df(grades, thresholds)
    recorded_df = sem_df[sem_df["Rata-rata"].notna()]

    if recorded_df.empty:
        render_empty_state(
            "Belum Ada Data Nilai",
            "Tambahkan nilai melalui menu 'Kelola Nilai' atau impor cadangan JSON di menu 'Backup & Data'.",
        )
        return

    # B. Academic Performance Overview + D. Academic Highlights
    chart_col, highlight_col = st.columns([1.7, 1], gap="large")

    with chart_col:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Ikhtisar Performa Akademik</p>
                <p class="section-desc">Perkembangan rata-rata nilai per semester (semester kosong tidak dihitung sebagai nol).</p>
            """,
            unsafe_allow_html=True,
        )
        fig = create_semester_progress_chart(
            sem_df,
            show_values=show_chart_values,
            line_color=PRIMARY_BLUE,
            decimals=decimals,
        )
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with highlight_col:
        highlights = get_academic_highlights(grades, aliases=aliases)
        best_subj = highlights["best_subject"]
        worst_subj = highlights["worst_subject"]
        best_sem = highlights["best_semester"]
        trend_label = highlights["trend_label"]
        trend_delta = highlights["trend_delta"]

        delta_text = ""
        if trend_delta is not None:
            sign = "+" if trend_delta > 0 else ""
            delta_text = f" ({sign}{trend_delta:.{decimals}f} poin)"

        st.markdown(
            f"""
            <div class="section-card">
                <p class="section-title">Sorotan Akademik</p>
                <p class="section-desc">Pencapaian utama berdasarkan seluruh data tercatat.</p>
                <div class="highlight-item">
                    <div class="highlight-label">Mata Pelajaran Tertinggi</div>
                    <p class="highlight-value">{html.escape(best_subj['name']) if best_subj else '—'}</p>
                    <div class="highlight-sub">{f"Rata-rata {best_subj['average']:.{decimals}f}" if best_subj else 'Belum ada data'}</div>
                </div>
                <div class="highlight-item">
                    <div class="highlight-label">Mata Pelajaran Terendah</div>
                    <p class="highlight-value">{html.escape(worst_subj['name']) if worst_subj else '—'}</p>
                    <div class="highlight-sub">{f"Rata-rata {worst_subj['average']:.{decimals}f}" if worst_subj else 'Belum ada data'}</div>
                </div>
                <div class="highlight-item">
                    <div class="highlight-label">Semester Terbaik</div>
                    <p class="highlight-value">{html.escape(best_sem['label']) if best_sem else '—'}</p>
                    <div class="highlight-sub">{f"Rata-rata {best_sem['average']:.{decimals}f}" if best_sem else 'Belum ada data'}</div>
                </div>
                <div class="highlight-item" style="margin-bottom:0;">
                    <div class="highlight-label">Tren Akademik Keseluruhan</div>
                    <p class="highlight-value">{html.escape(trend_label)}{html.escape(delta_text)}</p>
                    <div class="highlight-sub" style="color:#6B7280;">Perbandingan semester awal ke terbaru</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # C. Semester Summary Table
    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">Ringkasan Per Semester</p>
            <p class="section-desc">Rekapitulasi jumlah mata pelajaran, rata-rata nilai, dan kategori performa.</p>
        """,
        unsafe_allow_html=True,
    )

    table_cls = "clean-table compact" if compact_tables else "clean-table"
    rows_html = []
    for _, row in sem_df.iterrows():
        avg_str = format_decimal(row["Rata-rata"], decimals)
        badge_html = render_status_badge_html(row["Kategori"])
        rows_html.append(
            f"<tr>"
            f"<td>{html.escape(row['Kelas'])}</td>"
            f"<td>{html.escape(row['Semester'])}</td>"
            f"<td class='num-col'>{int(row['Jumlah Mapel'])}</td>"
            f"<td class='num-col'><strong>{avg_str}</strong></td>"
            f"<td>{badge_html}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <div class="clean-table-wrap">
            <table class="{table_cls}">
                <thead>
                    <tr>
                        <th>Kelas</th>
                        <th>Semester</th>
                        <th class="num-col">Jumlah Mapel</th>
                        <th class="num-col">Rata-rata</th>
                        <th>Kategori</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(rows_html)}
                </tbody>
            </table>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    st.switch_page("app.py")
