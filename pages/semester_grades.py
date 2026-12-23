"""Semester Grades page for Raport Tracker."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.calculations import (
    SEMESTER_ORDER,
    build_semester_summary_df,
    calculate_semester_average,
    classify_grade,
)
from utils.visualization import (
    format_decimal,
    format_raw_or_dash,
    render_empty_state,
    render_page_header,
    render_status_badge_html,
)


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render the Semester Grades overview and detail inspector."""
    thresholds = app_settings.get("thresholds", {"bagus": 85, "sedang": 80})
    prefs = app_settings.get("display_preferences", {})
    decimals = int(prefs.get("decimal_places", 2))
    compact_tables = bool(prefs.get("compact_tables", False))
    table_cls = "clean-table compact" if compact_tables else "clean-table"

    render_page_header(
        "Nilai Semester",
        "Ringkasan nilai raport per semester dari Kelas 10 hingga Kelas 12 beserta rincian setiap mata pelajaran.",
    )

    sem_df = build_semester_summary_df(grades, thresholds)

    # Filters
    f_col1, f_col2 = st.columns(2, gap="medium")
    with f_col1:
        selected_class = st.selectbox(
            "Filter Kelas",
            options=["Semua Kelas", "Kelas 10", "Kelas 11", "Kelas 12"],
        )
    with f_col2:
        selected_sem = st.selectbox(
            "Filter Semester",
            options=["Semua Semester", "Semester 1", "Semester 2"],
        )

    filtered_df = sem_df.copy()
    if selected_class != "Semua Kelas":
        filtered_df = filtered_df[filtered_df["Kelas"] == selected_class]
    if selected_sem != "Semua Semester":
        filtered_df = filtered_df[filtered_df["Semester"] == selected_sem]

    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">Tabel Ringkasan Semester</p>
            <p class="section-desc">Menampilkan seluruh semester yang sesuai dengan filter.</p>
        """,
        unsafe_allow_html=True,
    )

    rows_html = []
    for _, row in filtered_df.iterrows():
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

    # Detailed Semester Inspector
    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">Rincian Nilai per Semester</p>
            <p class="section-desc">Pilih semester untuk melihat daftar mata pelajaran, nilai, dan kategori performanya.</p>
        """,
        unsafe_allow_html=True,
    )

    semester_options = {full_label: (k, s) for k, s, _, full_label in SEMESTER_ORDER}
    default_idx = 0
    for idx, (_, _, _, full_label) in enumerate(SEMESTER_ORDER):
        k, s = semester_options[full_label]
        if grades.get(k, {}).get(s, {}):
            default_idx = idx

    chosen_label = st.selectbox(
        "Pilih Semester untuk Dilihat",
        options=list(semester_options.keys()),
        index=default_idx,
    )
    k_key, s_key = semester_options[chosen_label]
    sem_grades = grades.get(k_key, {}).get(s_key, {})

    if not sem_grades:
        render_empty_state(
            f"{chosen_label} Belum Memiliki Nilai",
            "Tambahkan nilai mata pelajaran untuk semester ini melalui menu 'Kelola Nilai'.",
        )
        st.markdown("</div>", unsafe_allow_html=True)
        return

    sem_avg = calculate_semester_average(sem_grades)
    sem_cat = classify_grade(sem_avg, thresholds)
    st.markdown(
        f"<p style='margin-bottom:0.75rem;font-size:0.9rem;color:#374151;'>"
        f"<strong>Rata-rata Semester:</strong> {format_decimal(sem_avg, decimals)} &nbsp;&middot;&nbsp; "
        f"<strong>Jumlah Mapel:</strong> {len(sem_grades)} &nbsp;&middot;&nbsp; "
        f"{render_status_badge_html(sem_cat)}</p>",
        unsafe_allow_html=True,
    )

    detail_rows_html = []
    for subj, score in sorted(sem_grades.items(), key=lambda x: x[0].lower()):
        cat = classify_grade(score, thresholds)
        detail_rows_html.append(
            f"<tr>"
            f"<td>{html.escape(subj)}</td>"
            f"<td class='num-col'><strong>{format_raw_or_dash(score)}</strong></td>"
            f"<td>{render_status_badge_html(cat)}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <div class="clean-table-wrap">
            <table class="{table_cls}">
                <thead>
                    <tr>
                        <th>Mata Pelajaran</th>
                        <th class="num-col">Nilai</th>
                        <th>Kategori</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(detail_rows_html)}
                </tbody>
            </table>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    st.switch_page("app.py")
