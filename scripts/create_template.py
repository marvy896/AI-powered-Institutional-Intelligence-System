from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "templates" / "imt_data_template.xlsx"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

sheets = {
    "Departments": ["department_id", "department_name", "school_name"],
    "Programmes": ["programme_id", "programme_name", "award_type", "department_id", "duration_years"],
    "Students": ["student_id", "registration_number", "first_name", "last_name", "other_names", "gender", "department_id", "programme_id", "current_level", "admission_session", "student_status"],
    "Staff": ["staff_id", "staff_number", "first_name", "last_name", "department_id", "role", "email"],
    "Academic_Sessions": ["session_id", "session_name", "semester", "start_date", "end_date", "is_current"],
    "Courses": ["course_id", "course_code", "course_title", "credit_units", "department_id", "level", "semester"],
    "Course_Registrations": ["registration_id", "student_id", "course_id", "session_id", "registration_date", "registration_status"],
    "Results": ["result_id", "student_id", "course_id", "session_id", "ca_score", "exam_score", "total_score", "grade", "grade_point", "result_status"],
    "Result_Submissions": ["submission_id", "department_id", "course_id", "session_id", "staff_id", "submission_status", "submitted_at", "approved_at", "remarks"],
}
with pd.ExcelWriter(OUTPUT, engine="openpyxl") as writer:
    for sheet, columns in sheets.items():
        pd.DataFrame(columns=columns).to_excel(writer, sheet_name=sheet, index=False)
print(f"Created {OUTPUT}")
