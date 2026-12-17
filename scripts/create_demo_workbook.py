from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "templates" / "imt_demo_data.xlsx"
workbook = {
    "Departments": [
        {"department_id":"D01","department_name":"Computer Science","school_name":"School of Applied Sciences"},
        {"department_id":"D02","department_name":"Electrical/Electronic Engineering","school_name":"School of Engineering"},
    ],
    "Programmes": [
        {"programme_id":"P01","programme_name":"Computer Science ND","award_type":"ND","department_id":"D01","duration_years":2},
        {"programme_id":"P02","programme_name":"Electrical Engineering HND","award_type":"HND","department_id":"D02","duration_years":2},
    ],
    "Students": [
        {"student_id":"ST001","registration_number":"IMT/CS/001","first_name":"Ada","last_name":"Okafor","gender":"Female","department_id":"D01","programme_id":"P01","current_level":"ND1","admission_session":"2025/2026","student_status":"Active"},
        {"student_id":"ST002","registration_number":"IMT/CS/002","first_name":"Chinedu","last_name":"Eze","gender":"Male","department_id":"D01","programme_id":"P01","current_level":"ND1","admission_session":"2025/2026","student_status":"Active"},
        {"student_id":"ST003","registration_number":"IMT/EE/001","first_name":"Ifeoma","last_name":"Nwosu","gender":"Female","department_id":"D02","programme_id":"P02","current_level":"HND1","admission_session":"2025/2026","student_status":"Active"},
        {"student_id":"ST004","registration_number":"IMT/EE/002","first_name":"Emeka","last_name":"Ugwu","gender":"Male","department_id":"D02","programme_id":"P02","current_level":"HND1","admission_session":"2025/2026","student_status":"Active"},
    ],
    "Staff": [
        {"staff_id":"F001","staff_number":"IMT-F001","first_name":"Grace","last_name":"Ibe","department_id":"D01","role":"Lecturer"},
        {"staff_id":"F002","staff_number":"IMT-F002","first_name":"Daniel","last_name":"Ani","department_id":"D02","role":"Lecturer"},
    ],
    "Academic_Sessions": [
        {"session_id":"AS01","session_name":"2025/2026","semester":"First","start_date":"2025-09-01","end_date":"2026-01-31","is_current":1},
    ],
    "Courses": [
        {"course_id":"C001","course_code":"CSC101","course_title":"Introduction to Computing","credit_units":3,"department_id":"D01","level":"ND1","semester":"First"},
        {"course_id":"C002","course_code":"CSC103","course_title":"Programming Fundamentals","credit_units":3,"department_id":"D01","level":"ND1","semester":"First"},
        {"course_id":"C003","course_code":"EEE101","course_title":"Basic Electrical Principles","credit_units":3,"department_id":"D02","level":"HND1","semester":"First"},
    ],
    "Course_Registrations": [
        {"registration_id":"CR001","student_id":"ST001","course_id":"C001","session_id":"AS01","registration_status":"Registered"},
        {"registration_id":"CR002","student_id":"ST002","course_id":"C001","session_id":"AS01","registration_status":"Registered"},
        {"registration_id":"CR003","student_id":"ST003","course_id":"C003","session_id":"AS01","registration_status":"Registered"},
        {"registration_id":"CR004","student_id":"ST004","course_id":"C003","session_id":"AS01","registration_status":"Registered"},
    ],
    "Results": [
        {"result_id":"R001","student_id":"ST001","course_id":"C001","session_id":"AS01","ca_score":28,"exam_score":54,"total_score":82,"grade":"A","grade_point":4.0,"result_status":"Published"},
        {"result_id":"R002","student_id":"ST002","course_id":"C001","session_id":"AS01","ca_score":22,"exam_score":39,"total_score":61,"grade":"B","grade_point":3.0,"result_status":"Published"},
        {"result_id":"R003","student_id":"ST003","course_id":"C003","session_id":"AS01","ca_score":16,"exam_score":24,"total_score":40,"grade":"F","grade_point":0.0,"result_status":"Published"},
        {"result_id":"R004","student_id":"ST004","course_id":"C003","session_id":"AS01","ca_score":25,"exam_score":35,"total_score":60,"grade":"B","grade_point":3.0,"result_status":"Published"},
    ],
    "Result_Submissions": [
        {"submission_id":"SUB001","department_id":"D01","course_id":"C001","session_id":"AS01","staff_id":"F001","submission_status":"Approved","submitted_at":"2026-01-20 10:00:00","approved_at":"2026-01-22 12:00:00","remarks":"Demo record"},
        {"submission_id":"SUB002","department_id":"D02","course_id":"C003","session_id":"AS01","staff_id":"F002","submission_status":"Pending","remarks":"Demo record - awaiting submission"},
    ],
}
with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
    for sheet, rows in workbook.items():
        pd.DataFrame(rows).to_excel(writer, sheet_name=sheet, index=False)
print(f"Created {OUT}")
