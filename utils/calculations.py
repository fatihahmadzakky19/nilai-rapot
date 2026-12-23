"""Reusable academic grade calculation and aggregation functions."""

from __future__ import annotations

from typing import Any

import pandas as pd

SEMESTER_ORDER: list[tuple[str, str, str, str]] = [
    ("kelas_10", "semester_1", "Kelas 10 S1", "Kelas 10 - Semester 1"),
    ("kelas_10", "semester_2", "Kelas 10 S2", "Kelas 10 - Semester 2"),
    ("kelas_11", "semester_1", "Kelas 11 S1", "Kelas 11 - Semester 1"),
    ("kelas_11", "semester_2", "Kelas 11 S2", "Kelas 11 - Semester 2"),
    ("kelas_12", "semester_1", "Kelas 12 S1", "Kelas 12 - Semester 1"),
    ("kelas_12", "semester_2", "Kelas 12 S2", "Kelas 12 - Semester 2"),
]

CLASS_LABELS: dict[str, str] = {
    "kelas_10": "Kelas 10",
    "kelas_11": "Kelas 11",
    "kelas_12": "Kelas 12",
}

SEMESTER_LABELS: dict[str, str] = {
    "semester_1": "Semester 1",
    "semester_2": "Semester 2",
}


def format_class_label(kelas: str) -> str:
    return CLASS_LABELS.get(kelas, kelas)


def format_semester_label(semester: str) -> str:
    return SEMESTER_LABELS.get(semester, semester)


def classify_grade(score: float | int | None, thresholds: dict[str, Any] | None = None) -> str:
    """Classify a grade dynamically using configurable thresholds.

    Default rules:
    - Bagus: >= 85
    - Sedang: >= 80 and < 85
    - Jelek: < 80
    """
    if score is None or (isinstance(score, float) and score != score):
        return "—"

    bagus = 85.0
    sedang = 80.0
    if thresholds:
        bagus = float(thresholds.get("bagus", 85))
        sedang = float(thresholds.get("sedang", 80))

    val = float(score)
    if val >= bagus:
        return "Bagus"
    if val >= sedang:
        return "Sedang"
    return "Jelek"


def calculate_semester_average(semester_grades: dict[str, int | float]) -> float | None:
    """Average = Sum of all valid subject grades / Number of recorded subjects."""
    if not semester_grades:
        return None
    values = [float(v) for v in semester_grades.values()]
    return round(sum(values) / len(values), 2)


def calculate_overall_average(grades: dict[str, dict[str, dict[str, int | float]]]) -> float | None:
    """Average = Sum of all recorded individual grades / Total number of recorded individual grades."""
    all_values: list[float] = []
    for kelas_key, sem_key, _, _ in SEMESTER_ORDER:
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})
        all_values.extend(float(v) for v in sem_dict.values())

    if not all_values:
        return None
    return round(sum(all_values) / len(all_values), 2)


def count_recorded_semesters(grades: dict[str, dict[str, dict[str, int | float]]]) -> int:
    """Return the number of semesters that contain at least one recorded grade."""
    count = 0
    for kelas_key, sem_key, _, _ in SEMESTER_ORDER:
        if grades.get(kelas_key, {}).get(sem_key, {}):
            count += 1
    return count


def get_latest_recorded_semester(
    grades: dict[str, dict[str, dict[str, int | float]]],
) -> dict[str, Any] | None:
    """Return metadata and average for the latest semester containing grades."""
    latest: dict[str, Any] | None = None
    for kelas_key, sem_key, short_label, full_label in SEMESTER_ORDER:
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})
        if sem_dict:
            latest = {
                "kelas": kelas_key,
                "semester": sem_key,
                "short_label": short_label,
                "full_label": full_label,
                "subject_count": len(sem_dict),
                "average": calculate_semester_average(sem_dict),
            }
    return latest


def resolve_subject_name(subject: str, aliases: dict[str, str] | None = None) -> str:
    """Resolve subject name using explicit alias mapping if configured; otherwise exact match."""
    if aliases and subject in aliases:
        return aliases[subject]
    return subject


def get_unique_subjects(
    grades: dict[str, dict[str, dict[str, int | float]]],
    aliases: dict[str, str] | None = None,
) -> list[str]:
    """Return sorted list of unique subject names across all semesters."""
    subjects: set[str] = set()
    for kelas_key, sem_key, _, _ in SEMESTER_ORDER:
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})
        for subj in sem_dict:
            subjects.add(resolve_subject_name(subj, aliases))
    return sorted(subjects)


def build_semester_summary_df(
    grades: dict[str, dict[str, dict[str, int | float]]],
    thresholds: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Build a summary table across all 6 semesters from Grade 10 to Grade 12."""
    rows: list[dict[str, Any]] = []
    for kelas_key, sem_key, short_label, full_label in SEMESTER_ORDER:
        sem_dict = grades.get(kelas_key, {}).get(sem_key, {})
        avg = calculate_semester_average(sem_dict)
        rows.append(
            {
                "kelas_key": kelas_key,
                "semester_key": sem_key,
                "Semester Label": short_label,
                "Full Label": full_label,
                "Kelas": format_class_label(kelas_key),
                "Semester": format_semester_label(sem_key),
                "Jumlah Mapel": len(sem_dict),
                "Rata-rata": avg,
                "Kategori": classify_grade(avg, thresholds),
            }
        )
    return pd.DataFrame(rows)


def build_subject_comparison_df(
    grades: dict[str, dict[str, dict[str, int | float]]],
    aliases: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Build a dynamic subject-by-semester comparison DataFrame.

    Missing grades remain None/NaN so they are never treated as zero in averages.
    """
    subjects = get_unique_subjects(grades, aliases=aliases)
    rows: list[dict[str, Any]] = []

    for subj in subjects:
        row: dict[str, Any] = {"Mata Pelajaran": subj}
        available_scores: list[float] = []

        for kelas_key, sem_key, short_label, _ in SEMESTER_ORDER:
            sem_dict = grades.get(kelas_key, {}).get(sem_key, {})
            matched_scores: list[float] = []
            for raw_subj, score in sem_dict.items():
                if resolve_subject_name(raw_subj, aliases) == subj:
                    matched_scores.append(float(score))

            if matched_scores:
                # If an explicit alias maps multiple entries in one semester, average them;
                # otherwise there is exactly one exact-match score.
                cell_val = sum(matched_scores) / len(matched_scores)
                row[short_label] = int(cell_val) if cell_val.is_integer() else round(cell_val, 2)
                available_scores.append(cell_val)
            else:
                row[short_label] = None

        row["Rata-rata"] = (
            round(sum(available_scores) / len(available_scores), 2)
            if available_scores
            else None
        )
        row["Tertinggi"] = (
            int(max(available_scores))
            if available_scores and max(available_scores).is_integer()
            else (round(max(available_scores), 2) if available_scores else None)
        )
        row["Terendah"] = (
            int(min(available_scores))
            if available_scores and min(available_scores).is_integer()
            else (round(min(available_scores), 2) if available_scores else None)
        )
        row["Jumlah Semester"] = len(available_scores)
        rows.append(row)

    return pd.DataFrame(rows)


def get_academic_highlights(
    grades: dict[str, dict[str, dict[str, int | float]]],
    aliases: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compute highest/lowest scoring subjects, best semester, and overall trend."""
    subj_df = build_subject_comparison_df(grades, aliases=aliases)
    sem_df = build_semester_summary_df(grades)
    recorded_sems = sem_df[sem_df["Rata-rata"].notna()]

    best_subject = None
    worst_subject = None
    if not subj_df.empty and subj_df["Rata-rata"].notna().any():
        valid_subj = subj_df[subj_df["Rata-rata"].notna()]
        max_row = valid_subj.loc[valid_subj["Rata-rata"].idxmax()]
        min_row = valid_subj.loc[valid_subj["Rata-rata"].idxmin()]
        best_subject = {
            "name": max_row["Mata Pelajaran"],
            "average": float(max_row["Rata-rata"]),
        }
        worst_subject = {
            "name": min_row["Mata Pelajaran"],
            "average": float(min_row["Rata-rata"]),
        }

    best_semester = None
    if not recorded_sems.empty:
        best_sem_row = recorded_sems.loc[recorded_sems["Rata-rata"].idxmax()]
        best_semester = {
            "label": best_sem_row["Full Label"],
            "average": float(best_sem_row["Rata-rata"]),
        }

    trend_label = "Belum Cukup Data"
    trend_delta = None
    if len(recorded_sems) >= 2:
        first_avg = float(recorded_sems.iloc[0]["Rata-rata"])
        last_avg = float(recorded_sems.iloc[-1]["Rata-rata"])
        trend_delta = round(last_avg - first_avg, 2)
        if trend_delta > 0:
            trend_label = "Meningkat"
        elif trend_delta < 0:
            trend_label = "Menurun"
        else:
            trend_label = "Stabil"

    return {
        "best_subject": best_subject,
        "worst_subject": worst_subject,
        "best_semester": best_semester,
        "trend_label": trend_label,
        "trend_delta": trend_delta,
    }


def get_semester_comparison(
    grades: dict[str, dict[str, dict[str, int | float]]],
    previous_key: tuple[str, str],
    current_key: tuple[str, str],
) -> dict[str, Any]:
    """Compare two semesters safely without claiming improvement when data is missing."""
    prev_dict = grades.get(previous_key[0], {}).get(previous_key[1], {})
    curr_dict = grades.get(current_key[0], {}).get(current_key[1], {})

    prev_avg = calculate_semester_average(prev_dict)
    curr_avg = calculate_semester_average(curr_dict)

    if prev_avg is None or curr_avg is None:
        return {
            "available": False,
            "previous_avg": prev_avg,
            "current_avg": curr_avg,
            "diff": None,
            "pct_change": None,
            "direction": "unavailable",
        }

    diff = round(curr_avg - prev_avg, 2)
    pct_change = round((diff / prev_avg) * 100, 2) if prev_avg != 0 else None

    if diff > 0:
        direction = "up"
    elif diff < 0:
        direction = "down"
    else:
        direction = "neutral"

    return {
        "available": True,
        "previous_avg": prev_avg,
        "current_avg": curr_avg,
        "diff": diff,
        "pct_change": pct_change,
        "direction": direction,
    }
