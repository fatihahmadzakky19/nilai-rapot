"""Main Streamlit entrypoint and persistent sidebar navigation for Raport Tracker."""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from pages import (
    backup,
    dashboard,
    grade_management,
    progress,
    semester_grades,
    settings as settings_page,
    subject_grades,
)
from utils.calculations import count_recorded_semesters, get_unique_subjects
from utils.data_manager import load_grades, load_settings

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"

NAV_ITEMS: list[tuple[str, str]] = [
    ("dashboard", "📊  Dashboard"),
    ("semester", "📚  Nilai Semester"),
    ("subject", "📖  Nilai Mata Pelajaran"),
    ("progress", "📈  Grafik Perkembangan"),
    ("manage", "✏️  Kelola Nilai"),
    ("backup", "💾  Backup & Data"),
    ("settings", "⚙️  Pengaturan"),
]


def _load_css() -> None:
    css_path = ASSETS_DIR / "style.css"
    if css_path.exists():
        css_text = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_text}</style>", unsafe_allow_html=True)


def _get_logo_data_uri() -> str:
    logo_path = ASSETS_DIR / "logo.png"
    if not logo_path.exists():
        return ""
    encoded = base64.b64encode(logo_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _init_session_state() -> None:
    if "grades" not in st.session_state or "grades_error" not in st.session_state:
        grades, err = load_grades()
        st.session_state["grades"] = grades
        st.session_state["grades_error"] = err

    if "settings" not in st.session_state:
        st.session_state["settings"] = load_settings()

    if "active_nav_key" not in st.session_state:
        st.session_state["active_nav_key"] = NAV_ITEMS[0][0]


def main() -> None:
    _init_session_state()
    app_settings = st.session_state["settings"]
    app_name = app_settings.get("app_name", "Raport Tracker")

    logo_path = ASSETS_DIR / "logo.png"
    st.set_page_config(
        page_title=app_name,
        page_icon=str(logo_path) if logo_path.exists() else "📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _load_css()

    grades = st.session_state["grades"]
    aliases = app_settings.get("subject_aliases", {})
    recorded_sems = count_recorded_semesters(grades)
    total_subjects = len(get_unique_subjects(grades, aliases=aliases))

    with st.sidebar:
        logo_uri = _get_logo_data_uri()
        logo_img = (
            f'<img src="{logo_uri}" width="36" height="36" style="border-radius:8px;" alt="Logo"/>'
            if logo_uri
            else '<div style="width:36px;height:36px;border-radius:8px;background:#356AE6;"></div>'
        )
        st.markdown(
            f"""
            <div class="sidebar-brand">
                {logo_img}
                <div>
                    <p class="sidebar-brand-title">{app_name}</p>
                    <p class="sidebar-brand-sub">Manajemen Nilai Raport</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        active_key = st.session_state["active_nav_key"]
        for key, label in NAV_ITEMS:
            is_active = key == active_key
            if st.button(
                label,
                key=f"nav_btn_{key}",
                type="primary" if is_active else "secondary",
                width="stretch",
            ):
                if not is_active:
                    st.session_state["active_nav_key"] = key
                    st.rerun()

        st.markdown(
            f"""
            <div class="sidebar-footer">
                <div><strong>Status Data</strong></div>
                <div>{recorded_sems}/6 semester terisi &middot; {total_subjects} mapel</div>
                <div style="margin-top:0.35rem;">Penyimpanan: JSON Lokal (UTF-8)</div>
                <div>Kelas 10 &ndash; Kelas 12</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if st.session_state.get("grades_error"):
        st.error(st.session_state["grades_error"])

    page_placeholder = st.empty()
    with page_placeholder.container():
        if active_key == "dashboard":
            dashboard.render(grades, app_settings)
        elif active_key == "semester":
            semester_grades.render(grades, app_settings)
        elif active_key == "subject":
            subject_grades.render(grades, app_settings)
        elif active_key == "progress":
            progress.render(grades, app_settings)
        elif active_key == "manage":
            grade_management.render(grades, app_settings)
        elif active_key == "backup":
            backup.render(grades, app_settings)
        elif active_key == "settings":
            settings_page.render(grades, app_settings)


if __name__ == "__main__":
    main()
