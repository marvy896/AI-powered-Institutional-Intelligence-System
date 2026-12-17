"""Institution-wide management metrics for the AI-IIS prototype."""
from __future__ import annotations
import sqlite3
import pandas as pd


def executive_metrics(conn: sqlite3.Connection) -> dict:
    queries = {
        "students": "SELECT COUNT(*) FROM students",
        "active_students": "SELECT COUNT(*) FROM students WHERE student_status='Active'",
        "staff": "SELECT COUNT(*) FROM staff",
        "departments": "SELECT COUNT(*) FROM departments",
        "programmes": "SELECT COUNT(*) FROM programmes",
        "courses": "SELECT COUNT(*) FROM courses",
        "registrations": "SELECT COUNT(*) FROM course_registrations WHERE registration_status IN ('Registered','Approved')",
        "results": "SELECT COUNT(*) FROM results",
    }
    return {key: int(conn.execute(sql).fetchone()[0] or 0) for key, sql in queries.items()}


def result_status_summary(conn: sqlite3.Connection, session_name: str | None = None,
                           department_name: str | None = None) -> pd.DataFrame:
    sql = """SELECT r.result_status AS status, COUNT(*) AS result_records
             FROM results r JOIN students s ON s.student_id=r.student_id
             JOIN departments d ON d.department_id=s.department_id
             JOIN academic_sessions a ON a.session_id=r.session_id
             WHERE 1=1"""
    params = []
    if session_name:
        sql += " AND a.session_name=?"; params.append(session_name)
    if department_name:
        sql += " AND d.department_name=?"; params.append(department_name)
    sql += " GROUP BY r.result_status ORDER BY r.result_status"
    return pd.read_sql_query(sql, conn, params=params)


def result_coverage(conn: sqlite3.Connection, session_name: str | None = None,
                    department_name: str | None = None) -> pd.DataFrame:
    """Compare active course registrations with result records, including missing results."""
    sql = """SELECT d.department_name,
                    COUNT(*) AS registered_course_records,
                    SUM(CASE WHEN r.result_id IS NOT NULL THEN 1 ELSE 0 END) AS results_entered,
                    SUM(CASE WHEN r.result_id IS NULL THEN 1 ELSE 0 END) AS missing_results,
                    SUM(CASE WHEN r.result_status='Draft' THEN 1 ELSE 0 END) AS draft_results,
                    SUM(CASE WHEN r.result_status='Submitted' THEN 1 ELSE 0 END) AS submitted_results,
                    SUM(CASE WHEN r.result_status='Approved' THEN 1 ELSE 0 END) AS approved_results,
                    SUM(CASE WHEN r.result_status='Published' THEN 1 ELSE 0 END) AS published_results,
                    SUM(CASE WHEN r.result_status='Withheld' THEN 1 ELSE 0 END) AS withheld_results
             FROM course_registrations cr
             JOIN students s ON s.student_id=cr.student_id
             JOIN departments d ON d.department_id=s.department_id
             JOIN academic_sessions a ON a.session_id=cr.session_id
             LEFT JOIN results r ON r.student_id=cr.student_id AND r.course_id=cr.course_id AND r.session_id=cr.session_id
             WHERE cr.registration_status IN ('Registered','Approved')"""
    params = []
    if session_name:
        sql += " AND a.session_name=?"; params.append(session_name)
    if department_name:
        sql += " AND d.department_name=?"; params.append(department_name)
    sql += " GROUP BY d.department_name ORDER BY d.department_name"
    df = pd.read_sql_query(sql, conn, params=params)
    if not df.empty:
        df["result_entry_rate"] = (df["results_entered"] / df["registered_course_records"] * 100).round(1)
        df["publication_rate"] = (df["published_results"] / df["registered_course_records"] * 100).round(1)
    return df


def missing_result_details(conn: sqlite3.Connection, session_name: str | None = None,
                           department_name: str | None = None) -> pd.DataFrame:
    sql = """SELECT s.registration_number,
                    TRIM(s.first_name || ' ' || COALESCE(s.other_names || ' ', '') || s.last_name) AS student_name,
                    d.department_name, c.course_code, c.course_title, a.session_name, a.semester
             FROM course_registrations cr
             JOIN students s ON s.student_id=cr.student_id
             JOIN departments d ON d.department_id=s.department_id
             JOIN courses c ON c.course_id=cr.course_id
             JOIN academic_sessions a ON a.session_id=cr.session_id
             LEFT JOIN results r ON r.student_id=cr.student_id AND r.course_id=cr.course_id AND r.session_id=cr.session_id
             WHERE cr.registration_status IN ('Registered','Approved') AND r.result_id IS NULL"""
    params = []
    if session_name:
        sql += " AND a.session_name=?"; params.append(session_name)
    if department_name:
        sql += " AND d.department_name=?"; params.append(department_name)
    sql += " ORDER BY d.department_name, s.registration_number, c.course_code"
    return pd.read_sql_query(sql, conn, params=params)
