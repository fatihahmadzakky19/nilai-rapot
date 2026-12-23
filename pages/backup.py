"""Backup, JSON restore, and CSV export page for Raport Tracker."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import streamlit as st

from utils.data_manager import (
    BACKUP_DIR,
    export_grades_json_str,
    export_subjects_csv,
    import_grades_json,
)
from utils.validators import validate_grades_structure
from utils.visualization import render_page_header


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render JSON backup/restore and CSV export controls."""
    aliases = app_settings.get("subject_aliases", {})

    render_page_header(
        "Backup & Data",
        "Unduh cadangan data dalam format JSON atau CSV, serta pulihkan data dari file JSON sebelumnya.",
    )

    col_json, col_csv = st.columns(2, gap="large")

    # JSON Backup & Export
    with col_json:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Backup JSON</p>
                <p class="section-desc">Unduh seluruh data nilai dengan struktur JSON asli (UTF-8) untuk pencadangan penuh.</p>
            """,
            unsafe_allow_html=True,
        )
        json_str = export_grades_json_str(grades)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        st.download_button(
            label="⬇️ Unduh Backup JSON",
            data=json_str.encode("utf-8"),
            file_name=f"raport_tracker_backup_{timestamp}.json",
            mime="application/json",
            type="primary",
            width="stretch",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # CSV Export
    with col_csv:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Ekspor CSV</p>
                <p class="section-desc">Ekspor nilai mata pelajaran lintas semester dalam format tabel CSV (nilai kosong dibiarkan kosong).</p>
            """,
            unsafe_allow_html=True,
        )
        csv_str = export_subjects_csv(grades, aliases=aliases)
        st.download_button(
            label="⬇️ Unduh Tabel Nilai CSV",
            data=csv_str.encode("utf-8-sig"),
            file_name=f"raport_tracker_nilai_{timestamp}.csv",
            mime="text/csv",
            type="secondary",
            width="stretch",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # JSON Import / Restore
    st.markdown(
        """
        <div class="section-card">
            <p class="section-title">Impor / Pulihkan Backup JSON</p>
            <p class="section-desc">Unggah file JSON hasil backup sebelumnya. Sistem akan memvalidasi struktur data dan membuat cadangan otomatis sebelum mengganti data saat ini.</p>
        """,
        unsafe_allow_html=True,
    )

    uploaded_file = st.file_uploader(
        "Pilih file backup (.json)",
        type=["json"],
        accept_multiple_files=False,
    )

    if uploaded_file is not None:
        raw_bytes = uploaded_file.getvalue()
        try:
            preview_data = json.loads(raw_bytes.decode("utf-8"))
            is_valid, err_msg = validate_grades_structure(preview_data)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            is_valid = False
            err_msg = f"File JSON tidak valid: {exc}"
            preview_data = None

        if not is_valid:
            st.error(f"Validasi gagal: {err_msg}")
        else:
            total_entries = sum(
                len(sem_dict)
                for kelas_dict in preview_data.values()
                for sem_dict in kelas_dict.values()
            )
            st.success(
                f"File JSON valid! Ditemukan total {total_entries} catatan nilai mata pelajaran."
            )
            st.warning(
                "Mengimpor file ini akan menggantikan seluruh data nilai yang ada saat ini (cadangan otomatis akan disimpan terlebih dahulu)."
            )
            confirm_replace = st.checkbox(
                "Saya mengerti dan ingin mengganti data saat ini dengan file backup ini.",
                key="confirm_json_import",
            )
            if st.button("Pulihkan Data JSON", type="primary", disabled=not confirm_replace):
                ok, msg, restored = import_grades_json(raw_bytes)
                if ok and restored is not None:
                    st.session_state["grades"] = restored
                    st.session_state["grades_error"] = None
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    st.caption(f"Folder cadangan otomatis lokal: `{BACKUP_DIR}`")
    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    st.switch_page("app.py")
