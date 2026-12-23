"""Grade Management (CRUD) page for Raport Tracker."""

from __future__ import annotations

from typing import Any

import streamlit as st

from utils.calculations import CLASS_LABELS, SEMESTER_LABELS
from utils.data_manager import add_grade, delete_grade, update_grade
from utils.validators import VALID_CLASSES, VALID_SEMESTERS
from utils.visualization import format_raw_or_dash, render_empty_state, render_page_header


def _select_class_and_semester(prefix: str) -> tuple[str, str]:
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        kelas_key = st.selectbox(
            "Kelas",
            options=list(VALID_CLASSES),
            format_func=lambda k: CLASS_LABELS[k],
            key=f"{prefix}_kelas",
        )
    with col2:
        sem_key = st.selectbox(
            "Semester",
            options=list(VALID_SEMESTERS),
            format_func=lambda s: SEMESTER_LABELS[s],
            key=f"{prefix}_semester",
        )
    return kelas_key, sem_key


def render(grades: dict[str, dict[str, dict[str, int | float]]], app_settings: dict[str, Any]) -> None:
    """Render Add, Edit, and Delete grade management tabs."""
    render_page_header(
        "Kelola Nilai",
        "Tambah, ubah, atau hapus nilai mata pelajaran. Setiap perubahan langsung tersimpan ke file JSON.",
    )

    tab_add, tab_edit, tab_delete = st.tabs(
        ["➕ Tambah Nilai", "✏️ Edit Nilai", "🗑️ Hapus Nilai"]
    )

    # A. Add Grade
    with tab_add:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Tambah Nilai Baru</p>
                <p class="section-desc">Masukkan mata pelajaran dan nilai (0–100) untuk semester yang dipilih.</p>
            """,
            unsafe_allow_html=True,
        )
        kelas_key, sem_key = _select_class_and_semester("add")

        with st.form("form_add_grade", clear_on_submit=False):
            subj_input = st.text_input(
                "Nama Mata Pelajaran",
                placeholder="Contoh: Matematika, Bahasa Indonesia, RPL",
            )
            score_input = st.number_input(
                "Nilai",
                min_value=0.0,
                max_value=100.0,
                value=85.0,
                step=1.0,
                format="%g",
            )
            submitted = st.form_submit_button("Simpan Nilai", type="primary")

        if submitted:
            ok, msg, updated = add_grade(
                grades,
                kelas_key,
                sem_key,
                subj_input,
                score_input,
            )
            if ok:
                st.session_state["grades"] = updated
                st.session_state["grades_error"] = None
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)

    # B. Edit Grade
    with tab_edit:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Edit Nilai yang Sudah Ada</p>
                <p class="section-desc">Pilih kelas dan semester, lalu pilih mata pelajaran yang ingin diperbarui.</p>
            """,
            unsafe_allow_html=True,
        )
        kelas_key, sem_key = _select_class_and_semester("edit")
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})

        if not sem_dict:
            render_empty_state(
                "Belum Ada Nilai pada Semester Ini",
                "Tambahkan nilai terlebih dahulu di tab 'Tambah Nilai' sebelum mengedit.",
            )
        else:
            subject_list = sorted(sem_dict.keys(), key=str.lower)
            selected_subj = st.selectbox(
                "Pilih Mata Pelajaran",
                options=subject_list,
                key="edit_subject_select",
            )
            current_score = float(sem_dict[selected_subj])

            with st.form("form_edit_grade"):
                new_subj = st.text_input(
                    "Nama Mata Pelajaran",
                    value=selected_subj,
                )
                new_score = st.number_input(
                    "Nilai Baru",
                    min_value=0.0,
                    max_value=100.0,
                    value=current_score,
                    step=1.0,
                    format="%g",
                )
                submitted_edit = st.form_submit_button("Simpan Perubahan", type="primary")

            if submitted_edit:
                ok, msg, updated = update_grade(
                    grades,
                    kelas_key,
                    sem_key,
                    selected_subj,
                    new_subj,
                    new_score,
                )
                if ok:
                    st.session_state["grades"] = updated
                    st.session_state["grades_error"] = None
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)

    # C. Delete Grade
    with tab_delete:
        st.markdown(
            """
            <div class="section-card">
                <p class="section-title">Hapus Nilai</p>
                <p class="section-desc">Pilih mata pelajaran yang ingin dihapus dan konfirmasikan sebelum menghapus.</p>
            """,
            unsafe_allow_html=True,
        )
        kelas_key, sem_key = _select_class_and_semester("delete")
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})

        if not sem_dict:
            render_empty_state(
                "Belum Ada Nilai pada Semester Ini",
                "Tidak ada mata pelajaran yang dapat dihapus pada semester ini.",
            )
        else:
            subject_list = sorted(sem_dict.keys(), key=str.lower)
            del_subj = st.selectbox(
                "Pilih Mata Pelajaran",
                options=subject_list,
                key="delete_subject_select",
            )
            curr_val = sem_dict[del_subj]
            st.info(
                f"Nilai saat ini untuk **{del_subj}** ({CLASS_LABELS[kelas_key]} - {SEMESTER_LABELS[sem_key]}): **{format_raw_or_dash(curr_val)}**"
            )

            confirm_del = st.checkbox(
                f"Saya yakin ingin menghapus nilai '{del_subj}' dari semester ini.",
                key="confirm_delete_checkbox",
            )
            if st.button("Hapus Nilai", type="primary", disabled=not confirm_del):
                ok, msg, updated = delete_grade(grades, kelas_key, sem_key, del_subj)
                if ok:
                    st.session_state["grades"] = updated
                    st.session_state["grades_error"] = None
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    st.switch_page("app.py")
