"""Settings page for Raport Tracker."""

from __future__ import annotations

from typing import Any

import streamlit as st

from utils.data_manager import (
    BACKUP_DIR,
    GRADES_FILE,
    SETTINGS_FILE,
    reset_all_grades,
    save_settings,
)
from utils.validators import validate_thresholds
from utils.visualization import render_page_header


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render application settings, thresholds, display preferences, and data reset."""
    render_page_header(
        "Pengaturan",
        "Konfigurasi nama aplikasi, ambang batas kategori nilai, preferensi tampilan, dan manajemen data.",
    )

    thresholds = app_settings.get("thresholds", {"bagus": 85, "sedang": 80})
    prefs = app_settings.get("display_preferences", {})

    with st.form("settings_form"):
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Identitas & Ambang Batas Nilai</p>
                <p class="section-desc">Perubahan ambang batas langsung memperbarui kategori pada seluruh tabel dan grafik.</p>
            """,
            unsafe_allow_html=True,
        )

        app_name_input = st.text_input(
            "Nama Aplikasi",
            value=app_settings.get("app_name", "Raport Tracker"),
        )

        t_col1, t_col2 = st.columns(2, gap="medium")
        with t_col1:
            bagus_input = st.number_input(
                "Batas Minimum Kategori 'Bagus' (≥)",
                min_value=1.0,
                max_value=100.0,
                value=float(thresholds.get("bagus", 85)),
                step=1.0,
                format="%g",
            )
        with t_col2:
            sedang_input = st.number_input(
                "Batas Minimum Kategori 'Sedang' (≥)",
                min_value=1.0,
                max_value=99.0,
                value=float(thresholds.get("sedang", 80)),
                step=1.0,
                format="%g",
            )
        st.caption(
            f"Aturan saat ini: Bagus ≥ {bagus_input:g} · Sedang ≥ {sedang_input:g} dan < {bagus_input:g} · Jelek < {sedang_input:g}"
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Preferensi Tampilan</p>
                <p class="section-desc">Sesuaikan format angka dan tampilan tabel maupun grafik.</p>
            """,
            unsafe_allow_html=True,
        )
        p_col1, p_col2 = st.columns(2, gap="medium")
        with p_col1:
            decimal_places = st.selectbox(
                "Jumlah Angka Desimal Rata-rata",
                options=[1, 2],
                index=1 if int(prefs.get("decimal_places", 2)) == 2 else 0,
            )
            show_chart_values = st.checkbox(
                "Tampilkan angka pada titik grafik",
                value=bool(prefs.get("show_chart_values", True)),
            )
        with p_col2:
            compact_tables = st.checkbox(
                "Gunakan tampilan tabel ringkas (compact)",
                value=bool(prefs.get("compact_tables", False)),
            )
            show_backup_reminder = st.checkbox(
                "Tampilkan pengingat backup data",
                value=bool(prefs.get("show_backup_reminder", True)),
            )
        st.markdown("</div>", unsafe_allow_html=True)

        save_btn = st.form_submit_button("Simpan Pengaturan", type="primary")

    if save_btn:
        cleaned_name = app_name_input.strip() or "Raport Tracker"
        ok_t, err_t = validate_thresholds(bagus_input, sedang_input)
        if not ok_t:
            st.error(err_t)
        else:
            new_settings = {
                "app_name": cleaned_name,
                "thresholds": {
                    "bagus": int(bagus_input) if bagus_input.is_integer() else round(bagus_input, 2),
                    "sedang": int(sedang_input) if sedang_input.is_integer() else round(sedang_input, 2),
                },
                "display_preferences": {
                    "decimal_places": int(decimal_places),
                    "show_chart_values": bool(show_chart_values),
                    "show_backup_reminder": bool(show_backup_reminder),
                    "compact_tables": bool(compact_tables),
                },
                "subject_aliases": app_settings.get("subject_aliases", {}),
            }
            ok_save, msg = save_settings(new_settings)
            if ok_save:
                st.session_state["settings"] = new_settings
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    # Data Location & Backup Reminder
    info_col, reset_col = st.columns(2, gap="large")

    with info_col:
        st.markdown(
            f"""
            <div class="section-card">
                <p class="section-title">Lokasi Penyimpanan Data</p>
                <p class="section-desc">Seluruh data disimpan secara lokal dalam format JSON (UTF-8).</p>
                <p style="font-size:0.84rem;margin-bottom:0.4rem;"><strong>File Nilai:</strong><br><code>{GRADES_FILE}</code></p>
                <p style="font-size:0.84rem;margin-bottom:0.4rem;"><strong>File Pengaturan:</strong><br><code>{SETTINGS_FILE}</code></p>
                <p style="font-size:0.84rem;margin-bottom:0;"><strong>Folder Cadangan Otomatis:</strong><br><code>{BACKUP_DIR}</code></p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if prefs.get("show_backup_reminder", True):
            st.info(
                "Pengingat Backup: Lakukan ekspor JSON secara berkala di menu 'Backup & Data' setelah menambahkan nilai semester baru."
            )

    with reset_col:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Reset Data Aplikasi</p>
                <p class="section-desc">Menghapus seluruh catatan nilai dan mengosongkan semua semester. Cadangan otomatis akan dibuat sebelum reset.</p>
            """,
            unsafe_allow_html=True,
        )
        confirm_reset = st.checkbox(
            "Saya yakin ingin mereset seluruh data nilai menjadi kosong.",
            key="confirm_reset_all",
        )
        if st.button("Reset Seluruh Data Nilai", type="primary", disabled=not confirm_reset):
            ok_reset, reset_msg, empty_grades = reset_all_grades()
            if ok_reset:
                st.session_state["grades"] = empty_grades
                st.session_state["grades_error"] = None
                st.success(reset_msg)
                st.rerun()
            else:
                st.error(reset_msg)
        st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    st.switch_page("app.py")
