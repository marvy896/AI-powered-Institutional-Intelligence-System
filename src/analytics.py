"""Core academic analytics for the AI-IIS Nigerian polytechnic prototype.

Grading bands follow the NBTE unified 4.00-point model. Institutional
assessment weighting, repeat-course treatment and progression rules must be
confirmed against the institution's approved academic regulations.
"""
from __future__ import annotations

import sqlite3
import pandas as pd

# Lower bound, upper bound, letter grade, grade point
NBTE_GRADING_SCALE = [
    (75, 100, "A", 4.00),
    (70, 74, "AB", 3.50),
    (65, 69, "B", 3.25),
    (60, 64, "BC", 3.00),
    (55, 59, "C", 2.75),
    (50, 54, "CD", 2.50),
    (45, 49, "D", 2.25),
    (40, 44, "E", 2.00),
    (0, 39, "F", 0.00),
]

RESULTS_INCLUDED_IN_GPA = ("Approved", "Published")


def grade_for_score(score: float) -> tuple[str, float]:
    """Return (letter grade, grade point) for a score from 0 to 100."""
    if pd.isna(score) or not 0 <= float(score) <= 100:
        raise ValueError("Total score must be a number between 0 and 100.")
    score = float(score)
    # Threshold comparisons also support decimal marks (e.g. 74.5 -> AB).
    for low, _high, grade, point in NBTE_GRADING_SCALE:
        if score >= low:
            return grade, point
    raise ValueError(f"No grading band found for score {score}.")


def diploma_classification(cgpa: float | None) -> str:
    if cgpa is None or pd.isna(cgpa):
        return "Not available"
    if cgpa >= 3.50:
        return "Distinction"
    if cgpa >= 3.00:
        return "Upper Credit"
    if cgpa >= 2.50:
        return "Lower Credit"
    if cgpa >= 2.00:
        return "Pass"
    return "Fail"


def load_results(conn: sqlite3.Connection) -> pd.DataFrame:
    """Load result rows with student, department, programme and course context."""
    return pd.read_sql_query(
        """SELECT r.result_id, r.student_id, s.registration_number,
                  TRIM(s.first_name || ' ' || COALESCE(s.other_names || ' ', '') || s.last_name) AS student_name,
                  s.department_id, d.department_name, p.award_type,
                  s.current_level, c.course_id, c.course_code, c.course_title,
                  c.credit_units, a.session_id, a.session_name, a.semester,
                  r.ca_score, r.exam_score, r.total_score, r.result_status
           FROM results r
           JOIN students s ON s.student_id = r.student_id
           JOIN departments d ON d.department_id = s.department_id
           JOIN programmes p ON p.programme_id = s.programme_id
           JOIN courses c ON c.course_id = r.course_id
           JOIN academic_sessions a ON a.session_id = r.session_id
           WHERE r.result_status IN ('Approved', 'Published')""", conn
    )


def enrich_results(results: pd.DataFrame) -> pd.DataFrame:
    """Calculate grades from total_score, rather than trusting stale imported grades."""
    df = results.copy()
    if df.empty:
        for col in ("grade", "grade_point", "quality_points", "outcome"):
            df[col] = pd.Series(dtype="object")
        return df
    grades_points = df["total_score"].apply(grade_for_score)
    df["grade"] = grades_points.map(lambda x: x[0])
    df["grade_point"] = grades_points.map(lambda x: x[1])
    df["quality_points"] = df["credit_units"].astype(float) * df["grade_point"]
    df["outcome"] = df["grade"].map(lambda g: "Pass" if g != "F" else "Fail")
    return df


def student_performance(results: pd.DataFrame) -> pd.DataFrame:
    """Return semester GPA and cumulative GPA for each student.

    CGPA here includes every approved/published attempt in the database. If IMT
    applies a repeat-course replacement/exclusion policy, configure that before
    treating the CGPA as an official transcript value.
    """
    df = enrich_results(results)
    cols = ["student_id", "registration_number", "student_name", "department_name",
            "award_type", "current_level", "session_name", "semester", "course_count",
            "registered_units", "failed_courses", "passed_courses", "gpa", "cgpa", "classification"]
    if df.empty:
        return pd.DataFrame(columns=cols)

    semester = (df.groupby(["student_id", "registration_number", "student_name", "department_name",
                            "award_type", "current_level", "session_name", "semester"], dropna=False)
                .agg(course_count=("course_id", "nunique"),
                     registered_units=("credit_units", "sum"),
                     quality_points=("quality_points", "sum"),
                     failed_courses=("outcome", lambda x: int((x == "Fail").sum())),
                     passed_courses=("outcome", lambda x: int((x == "Pass").sum())))
                .reset_index())
    semester["gpa"] = (semester["quality_points"] / semester["registered_units"]).round(2)

    cumulative = (df.groupby("student_id")
                  .agg(cumulative_quality_points=("quality_points", "sum"),
                       cumulative_units=("credit_units", "sum")))
    cumulative["cgpa"] = (cumulative["cumulative_quality_points"] / cumulative["cumulative_units"]).round(2)
    semester = semester.merge(cumulative[["cgpa"]], on="student_id", how="left")
    semester["classification"] = semester["cgpa"].apply(diploma_classification)
    return semester[cols].sort_values(["department_name", "registration_number", "session_name", "semester"])


def course_performance(results: pd.DataFrame) -> pd.DataFrame:
    df = enrich_results(results)
    cols = ["department_name", "course_code", "course_title", "session_name", "semester",
            "students_assessed", "pass_count", "fail_count", "pass_rate", "average_score", "average_grade_point"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    out = (df.groupby(["department_name", "course_code", "course_title", "session_name", "semester"], dropna=False)
           .agg(students_assessed=("student_id", "nunique"),
                pass_count=("outcome", lambda x: int((x == "Pass").sum())),
                fail_count=("outcome", lambda x: int((x == "Fail").sum())),
                average_score=("total_score", "mean"),
                average_grade_point=("grade_point", "mean"))
           .reset_index())
    out["pass_rate"] = (out["pass_count"] / out["students_assessed"] * 100).round(1)
    out["average_score"] = out["average_score"].round(1)
    out["average_grade_point"] = out["average_grade_point"].round(2)
    return out[cols].sort_values(["department_name", "course_code"])


def departmental_performance(results: pd.DataFrame) -> pd.DataFrame:
    df = enrich_results(results)
    cols = ["department_name", "students_assessed", "result_records", "pass_count", "fail_count",
            "pass_rate", "average_score", "average_gpa"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    students = student_performance(results)
    dept_gpa = (students.groupby("department_name")["gpa"].mean().rename("average_gpa"))
    out = (df.groupby("department_name")
           .agg(students_assessed=("student_id", "nunique"), result_records=("result_id", "count"),
                pass_count=("outcome", lambda x: int((x == "Pass").sum())),
                fail_count=("outcome", lambda x: int((x == "Fail").sum())),
                average_score=("total_score", "mean")))
    out["pass_rate"] = (out["pass_count"] / (out["pass_count"] + out["fail_count"]) * 100).round(1)
    out["average_score"] = out["average_score"].round(1)
    out = out.join(dept_gpa).reset_index()
    out["average_gpa"] = out["average_gpa"].round(2)
    return out[cols].sort_values("pass_rate", ascending=False)


def operational_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        """SELECT d.department_name,
                  COUNT(*) AS courses_expected,
                  SUM(CASE WHEN rs.submission_status IN ('Submitted','Approved') THEN 1 ELSE 0 END) AS submitted_or_approved,
                  SUM(CASE WHEN rs.submission_status = 'Approved' THEN 1 ELSE 0 END) AS approved,
                  SUM(CASE WHEN rs.submission_status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                  SUM(CASE WHEN rs.submission_status = 'Returned' THEN 1 ELSE 0 END) AS returned
           FROM result_submissions rs
           JOIN departments d ON d.department_id = rs.department_id
           GROUP BY d.department_name ORDER BY d.department_name""", conn
    )


def at_risk_students(results: pd.DataFrame, gpa_threshold: float = 2.00,
                     failed_course_threshold: int = 2) -> pd.DataFrame:
    """Rule-based screening only; not a validated prediction of failure/dropout."""
    perf = student_performance(results)
    if perf.empty:
        return perf
    flagged = perf[(perf["gpa"] < gpa_threshold) | (perf["failed_courses"] >= failed_course_threshold)].copy()
    flagged["risk_reason"] = flagged.apply(
        lambda r: "; ".join(reason for condition, reason in [
            (r["gpa"] < gpa_threshold, f"GPA below {gpa_threshold:.2f}"),
            (r["failed_courses"] >= failed_course_threshold, f"{failed_course_threshold}+ failed courses")
        ] if condition), axis=1)
    return flagged


def refresh_stored_grades(conn: sqlite3.Connection) -> int:
    """Update stored grade and grade_point for all records from total_score."""
    rows = conn.execute("SELECT result_id, total_score FROM results").fetchall()
    updates = []
    for row in rows:
        grade, point = grade_for_score(row["total_score"])
        updates.append((grade, point, row["result_id"]))
    conn.executemany("UPDATE results SET grade = ?, grade_point = ? WHERE result_id = ?", updates)
    return len(updates)
