"""Subject Grades comparison page for Raport Tracker."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.calculations import (
    SEMESTER_ORDER,
    build_subject_comparison_df,
    classify_grade,
)
from utils.visualization import (
    create_subject_progress_chart,
    create_subject_ranking_chart,
    format_decimal,
    format_raw_or_dash,
    render_empty_state,
    render_page_header,
    render_status_badge_html,
)


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render the Subject Grades cross-semester comparison and charts."""
    thresholds = app_settings.get("thresholds", {"bagus": 85, "sedang": 80})
    prefs = app_settings.get("display_preferences", {})
    decimals = int(prefs.get("decimal_places", 2))
    show_chart_values = bool(prefs.get("show_chart_values", True))
    compact_tables = bool(prefs.get("compact_tables", False))
    aliases = app_settings.get("subject_aliases", {})
    table_cls = "clean-table compact" if compact_tables else "clean-table"

    render_page_header(
        "Nilai Mata Pelajaran",
        "Perbandingan nilai setiap mata pelajaran lintas semester. Nilai kosong ditampilkan sebagai '—' dan tidak dihitung sebagai nol.",
    )

    subj_df = build_subject_comparison_df(grades, aliases=aliases)

    if subj_df.empty:
        render_empty_state(
            "Belum Ada Mata Pelajaran Tercatat",
            "Tambahkan nilai terlebih dahulu di menu 'Kelola Nilai' untuk melihat perbandingan mata pelajaran.",
        )
        return

    # Filters
    f_col1, f_col2 = st.columns([1.4, 1], gap="medium")
    with f_col1:
        search_query = st.text_input(
            "Cari Mata Pelajaran",
            placeholder="Ketik nama mata pelajaran (contoh: Matematika)...",
        ).strip().lower()
    with f_col2:
        cat_filter = st.selectbox(
            "Filter Kategori Rata-rata",
            options=["Semua Kategori", "Bagus", "Sedang", "Jelek"],
        )

    filtered_df = subj_df.copy()
    filtered_df["Kategori"] = filtered_df["Rata-rata"].apply(
        lambda v: classify_grade(v, thresholds)
    )

    if search_query:
        filtered_df = filtered_df[
            filtered_df["Mata Pelajaran"].str.lower().str.contains(search_query, regex=False)
        ]
    if cat_filter != "Semua Kategori":
        filtered_df = filtered_df[filtered_df["Kategori"] == cat_filter]

    # Subject Comparison Table
    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">Tabel Perbandingan Lintas Semester</p>
            <p class="section-desc">Pencocokan nama mata pelajaran bersifat persis (misal: Matematika dan Matematika Lanjut tetap terpisah).</p>
        """,
        unsafe_allow_html=True,
    )

    if filtered_df.empty:
        render_empty_state(
            "Tidak Ada Mata Pelajaran yang Cocok",
            "Ubah kata kunci pencarian atau filter kategori untuk menampilkan data.",
        )
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        sem_cols = [short_label for _, _, short_label, _ in SEMESTER_ORDER]
        headers_html = "".join(f"<th class='num-col'>{html.escape(c)}</th>" for c in sem_cols)

        rows_html = []
        for _, row in filtered_df.iterrows():
            sem_cells = "".join(
                f"<td class='num-col'>{format_raw_or_dash(row[c])}</td>"
                for c in sem_cols
            )
            avg_str = format_decimal(row["Rata-rata"], decimals)
            max_str = format_raw_or_dash(row["Tertinggi"])
            min_str = format_raw_or_dash(row["Terendah"])
            badge_html = render_status_badge_html(row["Kategori"])

            rows_html.append(
                f"<tr>"
                f"<td><strong>{html.escape(row['Mata Pelajaran'])}</strong></td>"
                f"{sem_cells}"
                f"<td class='num-col'><strong>{avg_str}</strong></td>"
                f"<td class='num-col'>{max_str}</td>"
                f"<td class='num-col'>{min_str}</td>"
                f"<td>{badge_html}</td>"
                f"</tr>"
            )

        st.markdown(
            f"""
            <div class="clean-table-wrap">
                <table class="{table_cls}">
                    <thead>
                        <tr>
                            <th>Mata Pelajaran</th>
                            {headers_html}
                            <th class="num-col">Rata-rata</th>
                            <th class="num-col">Tertinggi</th>
                            <th class="num-col">Terendah</th>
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

    # Subject Performance Charts
    if not filtered_df.empty:
        col_left, col_right = st.columns([1.15, 1], gap="large")

        with col_left:
            st.markdown(
                """
                <div class="section-card">
                    <p class="section-title">Peringkat Rata-rata Mata Pelajaran</p>
                    <p class="section-desc">Perbandingan rata-rata nilai setiap mata pelajaran.</p>
                """,
                unsafe_allow_html=True,
            )
            rank_fig = create_subject_ranking_chart(filtered_df, thresholds)
            st.plotly_chart(rank_fig, width="stretch", config={"displayModeBar": False})
            st.markdown("</div>", unsafe_allow_html=True)

        with col_right:
            st.markdown(
                """
                <div class="section-card">
                    <p class="section-title">Tren Nilai Mata Pelajaran</p>
                    <p class="section-desc">Pilih satu mata pelajaran untuk melihat perkembangannya per semester.</p>
                """,
                unsafe_allow_html=True,
            )
            chosen_subj = st.selectbox(
                "Pilih Mata Pelajaran",
                options=filtered_df["Mata Pelajaran"].tolist(),
                key="subject_page_chart_select",
            )
            chosen_row = filtered_df[filtered_df["Mata Pelajaran"] == chosen_subj].iloc[0]
            subj_fig = create_subject_progress_chart(
                chosen_subj,
                chosen_row,
                show_values=show_chart_values,
            )
            st.plotly_chart(subj_fig, width="stretch", config={"displayModeBar": False})
            st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    st.switch_page("app.py")
