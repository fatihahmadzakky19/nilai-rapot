"""Input and schema validation helpers for Raport Tracker."""

from __future__ import annotations

from typing import Any

VALID_CLASSES: tuple[str, ...] = ("kelas_10", "kelas_11", "kelas_12")
VALID_SEMESTERS: tuple[str, ...] = ("semester_1", "semester_2")


def validate_subject_name(name: Any) -> tuple[bool, str]:
    """Validate that a subject name is a non-empty string within reasonable bounds."""
    if not isinstance(name, str):
        return False, "Nama mata pelajaran harus berupa teks."

    cleaned = name.strip()
    if not cleaned:
        return False, "Nama mata pelajaran tidak boleh kosong."
    if len(cleaned) > 100:
        return False, "Nama mata pelajaran maksimal 100 karakter."
    if any(ord(ch) < 32 for ch in cleaned):
        return False, "Nama mata pelajaran mengandung karakter yang tidak valid."
    return True, ""


def validate_grade(value: Any) -> tuple[bool, str, int | float | None]:
    """Validate a numerical grade in the inclusive range [0, 100].

    Returns (is_valid, error_message, normalized_number).
    Whole numbers are normalized to int to keep raw grades clean.
    """
    if isinstance(value, bool) or value is None:
        return False, "Nilai harus berupa angka antara 0 dan 100.", None

    try:
        num = float(value)
    except (TypeError, ValueError):
        return False, "Nilai harus berupa angka yang valid.", None

    if num != num or num in (float("inf"), float("-inf")):
        return False, "Nilai tidak valid.", None

    if num < 0 or num > 100:
        return False, "Nilai harus berada di antara 0 dan 100.", None

    normalized: int | float = int(num) if num.is_integer() else round(num, 2)
    return True, "", normalized


def validate_thresholds(bagus: Any, sedang: Any) -> tuple[bool, str]:
    """Validate grade classification thresholds."""
    ok_b, _, val_b = validate_grade(bagus)
    ok_s, _, val_s = validate_grade(sedang)
    if not ok_b or not ok_s or val_b is None or val_s is None:
        return False, "Ambang batas harus berupa angka antara 0 dan 100."
    if val_s >= val_b:
        return False, "Batas nilai 'Sedang' harus lebih kecil dari batas 'Bagus'."
    if val_s <= 0:
        return False, "Batas nilai 'Sedang' harus lebih besar dari 0."
    return True, ""


def validate_grades_structure(data: Any) -> tuple[bool, str]:
    """Validate the nested JSON structure for grades."""
    if not isinstance(data, dict):
        return False, "Format data tidak valid: root JSON harus berupa objek."

    for kelas_key in VALID_CLASSES:
        if kelas_key not in data:
            return False, f"Struktur data tidak lengkap: '{kelas_key}' tidak ditemukan."
        kelas_val = data[kelas_key]
        if not isinstance(kelas_val, dict):
            return False, f"Data '{kelas_key}' harus berupa objek."

        for sem_key in VALID_SEMESTERS:
            if sem_key not in kelas_val:
                return (
                    False,
                    f"Struktur data tidak lengkap: '{kelas_key}.{sem_key}' tidak ditemukan.",
                )
            sem_val = kelas_val[sem_key]
            if not isinstance(sem_val, dict):
                return False, f"Data '{kelas_key}.{sem_key}' harus berupa objek."

            for subj, score in sem_val.items():
                ok_subj, err_subj = validate_subject_name(subj)
                if not ok_subj:
                    return False, f"Pada {kelas_key}.{sem_key}: {err_subj}"
                ok_score, err_score, _ = validate_grade(score)
                if not ok_score:
                    return (
                        False,
                        f"Pada {kelas_key}.{sem_key} ({subj}): {err_score}",
                    )

    extra_classes = set(data.keys()) - set(VALID_CLASSES)
    if extra_classes:
        return False, f"Kunci kelas tidak dikenal: {', '.join(sorted(extra_classes))}."

    for kelas_key in VALID_CLASSES:
        extra_sems = set(data[kelas_key].keys()) - set(VALID_SEMESTERS)
        if extra_sems:
            return (
                False,
                f"Kunci semester tidak dikenal pada {kelas_key}: {', '.join(sorted(extra_sems))}.",
            )

    return True, ""


def validate_settings_structure(data: Any) -> tuple[bool, str]:
    """Validate settings JSON structure."""
    if not isinstance(data, dict):
        return False, "Pengaturan harus berupa objek JSON."

    thresholds = data.get("thresholds", {})
    if not isinstance(thresholds, dict):
        return False, "Bagian 'thresholds' harus berupa objek."

    return validate_thresholds(
        thresholds.get("bagus", 85),
        thresholds.get("sedang", 80),
    )
