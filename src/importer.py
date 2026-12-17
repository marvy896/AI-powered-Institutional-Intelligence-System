from pathlib import Path
import sqlite3
import pandas as pd

from .database import get_connection, initialize_database

# Excel worksheet name -> database table and required columns.
SHEET_CONFIG = {
    "Departments": ("departments", ["department_id", "department_name"]),
    "Programmes": ("programmes", ["programme_id", "programme_name", "award_type", "department_id"]),
    "Students": ("students", ["student_id", "registration_number", "first_name", "last_name", "department_id", "programme_id"]),
    "Staff": ("staff", ["staff_id", "first_name", "last_name", "department_id"]),
    "Academic_Sessions": ("academic_sessions", ["session_id", "session_name", "semester"]),
    "Courses": ("courses", ["course_id", "course_code", "course_title", "credit_units", "department_id"]),
    "Course_Registrations": ("course_registrations", ["registration_id", "student_id", "course_id", "session_id"]),
    "Results": ("results", ["result_id", "student_id", "course_id", "session_id", "total_score"]),
    "Result_Submissions": ("result_submissions", ["submission_id", "department_id", "course_id", "session_id", "submission_status"]),
}


def import_workbook(file_or_path, db_path: Path | None = None) -> dict:
    """Import supported worksheets in dependency order. Existing IDs are updated."""
    initialize_database(db_path) if db_path else initialize_database()
    workbook = pd.ExcelFile(file_or_path)
    summary = {}
    # Map workbook programme IDs to the canonical IDs already stored in this database.
    # This handles re-imports where a programme has the same name/department but a
    # different ID from an earlier workbook or demo dataset.
    programme_id_map = {}

    with get_connection(db_path) if db_path else get_connection() as conn:
        for sheet_name, (table, required) in SHEET_CONFIG.items():
            if sheet_name not in workbook.sheet_names:
                continue
            df = pd.read_excel(workbook, sheet_name=sheet_name)
            df = df.dropna(how="all")
            missing = [column for column in required if column not in df.columns]
            if missing:
                raise ValueError(f"Worksheet '{sheet_name}' is missing columns: {', '.join(missing)}")
            if df.empty:
                summary[sheet_name] = 0
                continue
            df = df.where(pd.notna(df), None)

            if table == "programmes":
                # The schema has both a primary-key constraint on programme_id and a
                # natural uniqueness constraint on (programme_name, department_id).
                # Resolve natural-key matches first so importing updated workbooks is safe.
                for row in df.to_dict(orient="records"):
                    incoming_id = row.get("programme_id")
                    existing = conn.execute(
                        "SELECT programme_id FROM programmes "
                        "WHERE programme_name = ? AND department_id = ?",
                        (row.get("programme_name"), row.get("department_id")),
                    ).fetchone()
                    if existing:
                        programme_id_map[incoming_id] = existing["programme_id"]
                    else:
                        # If the same natural key appears more than once in this workbook,
                        # the first incoming ID becomes the canonical ID for this import.
                        natural_key = (row.get("programme_name"), row.get("department_id"))
                        earlier = conn.execute(
                            "SELECT programme_id FROM programmes "
                            "WHERE programme_name = ? AND department_id = ?",
                            natural_key,
                        ).fetchone()
                        if earlier:
                            programme_id_map[incoming_id] = earlier["programme_id"]
                        else:
                            programme_id_map[incoming_id] = incoming_id
                            conn.execute(
                                "INSERT INTO programmes "
                                "(programme_id, programme_name, award_type, department_id, duration_years) "
                                "VALUES (?, ?, ?, ?, ?) "
                                "ON CONFLICT(programme_id) DO UPDATE SET "
                                "programme_name=excluded.programme_name, "
                                "award_type=excluded.award_type, "
                                "department_id=excluded.department_id, "
                                "duration_years=excluded.duration_years",
                                (incoming_id, row.get("programme_name"), row.get("award_type"),
                                 row.get("department_id"), row.get("duration_years")),
                            )
                # Programme rows have been safely inserted/merged above.
                summary[sheet_name] = len(df)
                continue

            if table == "students" and "programme_id" in df.columns:
                df["programme_id"] = df["programme_id"].map(
                    lambda value: programme_id_map.get(value, value)
                )

            columns = list(df.columns)
            placeholders = ", ".join(["?"] * len(columns))
            column_sql = ", ".join([f'"{c}"' for c in columns])
            # Upsert by the first *_id column, which is the primary key for each table.
            primary_key = next((c for c in columns if c.endswith("_id") and c != "department_id" and c != "course_id" and c != "session_id" and c != "student_id" and c != "staff_id"), None)
            if table == "departments": primary_key = "department_id"
            elif table == "programmes": primary_key = "programme_id"
            elif table == "students": primary_key = "student_id"
            elif table == "staff": primary_key = "staff_id"
            elif table == "academic_sessions": primary_key = "session_id"
            elif table == "courses": primary_key = "course_id"
            elif table == "course_registrations": primary_key = "registration_id"
            elif table == "results": primary_key = "result_id"
            elif table == "result_submissions": primary_key = "submission_id"
            update_cols = [c for c in columns if c != primary_key]
            if update_cols:
                updates = ", ".join([f'"{c}"=excluded."{c}"' for c in update_cols])
                sql = f'INSERT INTO "{table}" ({column_sql}) VALUES ({placeholders}) ON CONFLICT("{primary_key}") DO UPDATE SET {updates}'
            else:
                sql = f'INSERT OR IGNORE INTO "{table}" ({column_sql}) VALUES ({placeholders})'
            conn.executemany(sql, [tuple(row) for row in df.itertuples(index=False, name=None)])
            summary[sheet_name] = len(df)
        # Keep stored grade fields aligned with the NBTE 4-point model.
        from .analytics import refresh_stored_grades
        refresh_stored_grades(conn)
    return summary
