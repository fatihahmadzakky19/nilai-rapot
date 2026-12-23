"""Academic Progress analytics page for Raport Tracker."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.calculations import (
    SEMESTER_ORDER,
    build_semester_summary_df,
    build_subject_comparison_df,
    get_semester_comparison,
)
from utils.visualization import (
    ACCENT_GREEN,
    NEUTRAL_GRAY,
    PRIMARY_BLUE,
    STATUS_GOOD,
    STATUS_POOR,
    create_semester_progress_chart,
    create_subject_progress_chart,
    format_decimal,
    render_empty_state,
    render_page_header,
)


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render overall progress, subject progress, and semester comparison."""
    thresholds = app_settings.get("thresholds", {"bagus": 85, "sedang": 80})
    prefs = app_settings.get("display_preferences", {})
    decimals = int(prefs.get("decimal_places", 2))
    show_chart_values = bool(prefs.get("show_chart_values", True))
    aliases = app_settings.get("subject_aliases", {})

    render_page_header(
        "Grafik Perkembangan",
        "Analisis tren nilai raport secara keseluruhan, per mata pelajaran, serta perbandingan antarsemester.",
    )

    sem_df = build_semester_summary_df(grades, thresholds)
    recorded_df = sem_df[sem_df["Rata-rata"].notna()]

    if recorded_df.empty:
        render_empty_state(
            "Belum Ada Data untuk Dianalisis",
            "Tambahkan nilai di menu 'Kelola Nilai' agar grafik perkembangan dapat ditampilkan.",
        )
        return

    # A. Overall Progress Chart
    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">A. Grafik Perkembangan Keseluruhan</p>
            <p class="section-desc">Rata-rata nilai dari Kelas 10 Semester 1 hingga Kelas 12 Semester 2 (semester kosong dikecualikan).</p>
        """,
        unsafe_allow_html=True,
    )
    overall_fig = create_semester_progress_chart(
        sem_df,
        show_values=show_chart_values,
        line_color=PRIMARY_BLUE,
        decimals=decimals,
    )
    st.plotly_chart(overall_fig, width="stretch", config={"displayModeBar": False})
    st.markdown("</div>", unsafe_allow_html=True)

    # B. Subject Progress Chart & C. Semester Comparison
    col_subj, col_comp = st.columns([1.2, 1], gap="large")

    with col_subj:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">B. Grafik Perkembangan Mata Pelajaran</p>
                <p class="section-desc">Pilih mata pelajaran untuk memantau perubahan nilainya antarsemester.</p>
            """,
            unsafe_allow_html=True,
        )
        subj_df = build_subject_comparison_df(grades, aliases=aliases)
        if subj_df.empty:
            render_empty_state("Tidak Ada Mata Pelajaran", "Belum ada mata pelajaran tercatat.")
        else:
            selected_subj = st.selectbox(
                "Pilih Mata Pelajaran",
                options=subj_df["Mata Pelajaran"].tolist(),
                key="progress_subject_select",
            )
            subj_row = subj_df[subj_df["Mata Pelajaran"] == selected_subj].iloc[0]
            subj_fig = create_subject_progress_chart(
                selected_subj,
                subj_row,
                show_values=show_chart_values,
            )
            st.plotly_chart(subj_fig, width="stretch", config={"displayModeBar": False})
        st.markdown("</div>", unsafe_allow_html=True)

    with col_comp:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">C. Perbandingan Semester</p>
                <p class="section-desc">Bandingkan rata-rata dua semester untuk melihat peningkatan atau penurunan nilai.</p>
            """,
            unsafe_allow_html=True,
        )
        sem_options = {full_label: (k, s) for k, s, _, full_label in SEMESTER_ORDER}
        labels = list(sem_options.keys())

        # Default to the two most recent recorded semesters if available
        recorded_indices = [
            i
            for i, (k, s, _, _) in enumerate(SEMESTER_ORDER)
            if grades.get(k, {}).get(s, {})
        ]
        default_curr_idx = recorded_indices[-1] if recorded_indices else 0
        default_prev_idx = (
            recorded_indices[-2]
            if len(recorded_indices) >= 2
            else max(0, default_curr_idx - 1)
        )

        prev_label = st.selectbox(
            "Semester Pembanding (Sebelumnya)",
            options=labels,
            index=default_prev_idx,
            key="comp_prev_sem",
        )
        curr_label = st.selectbox(
            "Semester Target (Saat Ini)",
            options=labels,
            index=default_curr_idx,
            key="comp_curr_sem",
        )

        comp = get_semester_comparison(
            grades,
            previous_key=sem_options[prev_label],
            current_key=sem_options[curr_label],
        )

        if not comp["available"]:
            st.info(
                "Perbandingan belum dapat dihitung karena salah satu semester belum memiliki data nilai."
            )
        else:
            prev_avg_str = format_decimal(comp["previous_avg"], decimals)
            curr_avg_str = format_decimal(comp["current_avg"], decimals)
            diff = comp["diff"]
            pct = comp["pct_change"]
            direction = comp["direction"]

            if direction == "up":
                color = STATUS_GOOD
                indicator_text = "Meningkat"
                sign = "+"
                arrow = "▲"
            elif direction == "down":
                color = STATUS_POOR
                indicator_text = "Menurun"
                sign = ""
                arrow = "▼"
            else:
                color = NEUTRAL_GRAY
                indicator_text = "Tidak Berubah"
                sign = ""
                arrow = "•"

            pct_str = f" ({sign}{pct:.{decimals}f}%)" if pct is not None else ""

            st.markdown(
                f"""
                <div style="border:1px solid #E5E7EB;border-radius:10px;padding:1rem;background:#F9FAFB;margin-top:0.5rem;">
                    <div style="display:flex;justify-content:space-between;margin-bottom:0.75rem;">
                        <div>
                            <div style="font-size:0.75rem;color:#6B7280;font-weight:500;">{html.escape(prev_label)}</div>
                            <div style="font-size:1.35rem;font-weight:700;color:#111827;">{prev_avg_str}</div>
                        </div>
                        <div style="text-align:right;">
                            <div style="font-size:0.75rem;color:#6B7280;font-weight:500;">{html.escape(curr_label)}</div>
                            <div style="font-size:1.35rem;font-weight:700;color:#111827;">{curr_avg_str}</div>
                        </div>
                    </div>
                    <div style="border-top:1px solid #E5E7EB;padding-top:0.75rem;display:flex;align-items:center;justify-content:space-between;">
                        <span style="font-size:0.85rem;color:#4B5563;font-weight:500;">Selisih Perubahan</span>
                        <span style="font-size:0.95rem;font-weight:700;color:{color};">
                            {arrow} {indicator_text}: {sign}{diff:.{decimals}f} poin{pct_str}
                        </span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    st.switch_page("app.py")
