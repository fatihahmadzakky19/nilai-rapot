"""JSON persistence, atomic writes, backup, and CSV/JSON export for Raport Tracker."""

from __future__ import annotations

import copy
import csv
import io
import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from utils.calculations import SEMESTER_ORDER, build_subject_comparison_df
from utils.validators import (
    VALID_CLASSES,
    VALID_SEMESTERS,
    validate_grade,
    validate_grades_structure,
    validate_settings_structure,
    validate_subject_name,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BACKUP_DIR = DATA_DIR / "backups"
GRADES_FILE = DATA_DIR / "nilai.json"
SETTINGS_FILE = DATA_DIR / "settings.json"


def get_empty_grades_structure() -> dict[str, dict[str, dict[str, int | float]]]:
    """Return a clean empty grade structure for Grades 10-12."""
    return {
        kelas: {sem: {} for sem in VALID_SEMESTERS}
        for kelas in VALID_CLASSES
    }


def get_default_settings() -> dict[str, Any]:
    """Return default application settings."""
    return {
        "app_name": "Raport Tracker",
        "thresholds": {
            "bagus": 85,
            "sedang": 80,
        },
        "display_preferences": {
            "decimal_places": 2,
            "show_chart_values": True,
            "show_backup_reminder": True,
            "compact_tables": False,
        },
        "subject_aliases": {},
    }


def _atomic_write_json(target_path: Path, payload: dict[str, Any]) -> None:
    """Safely write JSON using a temporary file and atomic replacement."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target_path.parent),
        prefix=f".{target_path.stem}_",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def create_auto_backup(reason: str = "auto") -> Path | None:
    """Create a timestamped backup of nilai.json before destructive operations."""
    if not GRADES_FILE.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_reason = "".join(c for c in reason if c.isalnum() or c in ("-", "_")) or "auto"
    backup_path = BACKUP_DIR / f"nilai_backup_{timestamp}_{safe_reason}.json"
    shutil.copy2(GRADES_FILE, backup_path)
    return backup_path


def load_grades() -> tuple[dict[str, dict[str, dict[str, int | float]]], str | None]:
    """Load grades from nilai.json.

    Never silently overwrites corrupted or invalid user data.
    Returns (grades_dict, error_message_or_none).
    """
    if not GRADES_FILE.exists():
        empty = get_empty_grades_structure()
        _atomic_write_json(GRADES_FILE, empty)
        return empty, None

    try:
        raw_text = GRADES_FILE.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        return (
            get_empty_grades_structure(),
            f"Gagal membaca file data nilai ({GRADES_FILE.name}): {exc}. File asli tidak ditimpa.",
        )

    is_valid, err_msg = validate_grades_structure(data)
    if not is_valid:
        return (
            get_empty_grades_structure(),
            f"Format {GRADES_FILE.name} tidak valid: {err_msg}. File asli tidak ditimpa.",
        )

    return data, None


def save_grades(grades: dict[str, dict[str, dict[str, int | float]]]) -> tuple[bool, str]:
    """Validate and atomically save grades to nilai.json."""
    is_valid, err_msg = validate_grades_structure(grades)
    if not is_valid:
        return False, err_msg

    try:
        _atomic_write_json(GRADES_FILE, grades)
        return True, "Data nilai berhasil disimpan."
    except OSError as exc:
        return False, f"Gagal menyimpan file nilai: {exc}"


def load_settings() -> dict[str, Any]:
    """Load settings from settings.json, falling back to defaults if missing/invalid."""
    defaults = get_default_settings()
    if not SETTINGS_FILE.exists():
        _atomic_write_json(SETTINGS_FILE, defaults)
        return defaults

    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return defaults

    ok, _ = validate_settings_structure(data)
    if not ok:
        return defaults

    merged = copy.deepcopy(defaults)
    if isinstance(data.get("app_name"), str) and data["app_name"].strip():
        merged["app_name"] = data["app_name"].strip()
    if isinstance(data.get("thresholds"), dict):
        merged["thresholds"].update(data["thresholds"])
    if isinstance(data.get("display_preferences"), dict):
        merged["display_preferences"].update(data["display_preferences"])
    if isinstance(data.get("subject_aliases"), dict):
        merged["subject_aliases"] = data["subject_aliases"]
    return merged


def save_settings(settings: dict[str, Any]) -> tuple[bool, str]:
    """Validate and atomically save settings to settings.json."""
    ok, err = validate_settings_structure(settings)
    if not ok:
        return False, err

    try:
        _atomic_write_json(SETTINGS_FILE, settings)
        return True, "Pengaturan berhasil disimpan."
    except OSError as exc:
        return False, f"Gagal menyimpan pengaturan: {exc}"


def add_grade(
    grades: dict[str, dict[str, dict[str, int | float]]],
    kelas: str,
    semester: str,
    subject: str,
    score: Any,
) -> tuple[bool, str, dict[str, dict[str, dict[str, int | float]]]]:
    """Add a new subject grade to a specific class and semester."""
    if kelas not in VALID_CLASSES or semester not in VALID_SEMESTERS:
        return False, "Kelas atau semester tidak valid.", grades

    ok_subj, err_subj = validate_subject_name(subject)
    if not ok_subj:
        return False, err_subj, grades

    ok_score, err_score, normalized_score = validate_grade(score)
    if not ok_score or normalized_score is None:
        return False, err_score, grades

    cleaned_subject = subject.strip()
    sem_dict = grades[kelas][semester]
    if cleaned_subject in sem_dict:
        return (
            False,
            f"Mata pelajaran '{cleaned_subject}' sudah ada pada semester ini. Gunakan menu Edit Nilai untuk mengubahnya.",
            grades,
        )

    updated = copy.deepcopy(grades)
    updated[kelas][semester][cleaned_subject] = normalized_score
    ok_save, save_msg = save_grades(updated)
    if not ok_save:
        return False, save_msg, grades
    return True, f"Nilai '{cleaned_subject}' ({normalized_score}) berhasil ditambahkan.", updated


def update_grade(
    grades: dict[str, dict[str, dict[str, int | float]]],
    kelas: str,
    semester: str,
    old_subject: str,
    new_subject: str,
    new_score: Any,
) -> tuple[bool, str, dict[str, dict[str, dict[str, int | float]]]]:
    """Update an existing subject name and/or grade in a semester."""
    if kelas not in VALID_CLASSES or semester not in VALID_SEMESTERS:
        return False, "Kelas atau semester tidak valid.", grades

    sem_dict = grades[kelas][semester]
    if old_subject not in sem_dict:
        return False, f"Mata pelajaran '{old_subject}' tidak ditemukan.", grades

    ok_subj, err_subj = validate_subject_name(new_subject)
    if not ok_subj:
        return False, err_subj, grades

    ok_score, err_score, normalized_score = validate_grade(new_score)
    if not ok_score or normalized_score is None:
        return False, err_score, grades

    cleaned_new = new_subject.strip()
    if cleaned_new != old_subject and cleaned_new in sem_dict:
        return (
            False,
            f"Mata pelajaran '{cleaned_new}' sudah ada pada semester ini.",
            grades,
        )

    updated = copy.deepcopy(grades)
    # Preserve key order if subject name did not change; otherwise replace key.
    if cleaned_new == old_subject:
        updated[kelas][semester][old_subject] = normalized_score
    else:
        rebuilt: dict[str, int | float] = {}
        for k, v in updated[kelas][semester].items():
            if k == old_subject:
                rebuilt[cleaned_new] = normalized_score
            else:
                rebuilt[k] = v
        updated[kelas][semester] = rebuilt

    ok_save, save_msg = save_grades(updated)
    if not ok_save:
        return False, save_msg, grades
    return True, f"Nilai '{cleaned_new}' berhasil diperbarui menjadi {normalized_score}.", updated


def delete_grade(
    grades: dict[str, dict[str, dict[str, int | float]]],
    kelas: str,
    semester: str,
    subject: str,
) -> tuple[bool, str, dict[str, dict[str, dict[str, int | float]]]]:
    """Delete a subject grade from a specific class and semester."""
    if kelas not in VALID_CLASSES or semester not in VALID_SEMESTERS:
        return False, "Kelas atau semester tidak valid.", grades

    if subject not in grades[kelas][semester]:
        return False, f"Mata pelajaran '{subject}' tidak ditemukan.", grades

    updated = copy.deepcopy(grades)
    del updated[kelas][semester][subject]
    ok_save, save_msg = save_grades(updated)
    if not ok_save:
        return False, save_msg, grades
    return True, f"Nilai '{subject}' berhasil dihapus.", updated


def import_grades_json(raw_bytes: bytes) -> tuple[bool, str, dict[str, dict[str, dict[str, int | float]]] | None]:
    """Validate uploaded JSON bytes, create an automatic backup, and replace grades."""
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, f"File JSON tidak dapat dibaca: {exc}", None

    ok, err = validate_grades_structure(parsed)
    if not ok:
        return False, f"Validasi struktur gagal: {err}", None

    create_auto_backup(reason="before_import")
    ok_save, save_msg = save_grades(parsed)
    if not ok_save:
        return False, save_msg, None
    return True, "Data berhasil diimpor dan menggantikan data sebelumnya.", parsed


def reset_all_grades() -> tuple[bool, str, dict[str, dict[str, dict[str, int | float]]]]:
    """Create a backup and reset all grades to empty semesters."""
    create_auto_backup(reason="before_reset")
    empty = get_empty_grades_structure()
    ok_save, save_msg = save_grades(empty)
    if not ok_save:
        return False, save_msg, empty
    return True, "Seluruh data nilai berhasil direset (cadangan otomatis telah dibuat).", empty


def export_grades_json_str(grades: dict[str, dict[str, dict[str, int | float]]]) -> str:
    """Serialize grades to a formatted UTF-8 JSON string."""
    return json.dumps(grades, ensure_ascii=False, indent=2) + "\n"


def export_subjects_csv(
    grades: dict[str, dict[str, dict[str, int | float]]],
    aliases: dict[str, str] | None = None,
) -> str:
    """Export subject grades across semesters as CSV with empty cells for missing values."""
    df = build_subject_comparison_df(grades, aliases=aliases)
    sem_cols = [short_label for _, _, short_label, _ in SEMESTER_ORDER]
    export_cols = ["Mata Pelajaran"] + sem_cols + ["Rata-rata"]

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(export_cols)

    for _, row in df.iterrows():
        out_row: list[Any] = [row["Mata Pelajaran"]]
        for col in sem_cols:
            val = row[col]
            if val is None or (isinstance(val, float) and val != val):
                out_row.append("")
            else:
                out_row.append(int(val) if float(val).is_integer() else round(float(val), 2))
        avg_val = row["Rata-rata"]
        if avg_val is None or (isinstance(avg_val, float) and avg_val != avg_val):
            out_row.append("")
        else:
            out_row.append(round(float(avg_val), 2))
        writer.writerow(out_row)

    return buffer.getvalue()
