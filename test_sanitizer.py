
import pandas as pd

from src.decision_support import sanitize_evidence_for_llm

# Simulated evidence containing both safe and sensitive data
sample_evidence = {
    "metrics": {
        "students": 100,
        "staff": 15,
        "departments": 5,
    },
    "pass_rate": 78.5,
    "department_performance": pd.DataFrame([
        {
            "department_name": "Computer Science",
            "students_assessed": 40,
            "pass_rate": 80.0,
        },
        {
            "department_name": "Business Administration",
            "students_assessed": 3,
            "pass_rate": 66.7,
        },
    ]),
    "risk_screening": pd.DataFrame([
        {
            "student_name": "Test Student",
            "registration_number": "IMT/001",
            "gpa": 1.5,
        }
    ]),
    "missing_results": pd.DataFrame([
        {
            "student_name": "Test Student",
            "registration_number": "IMT/001",
            "course_code": "CSC101",
        }
    ]),
}

safe = sanitize_evidence_for_llm(sample_evidence)

print("SANITIZED EVIDENCE:")
print(safe)

print("\nPRIVACY TESTS:")

assert "risk_screening" not in safe
assert "missing_results" not in safe
assert "registration_number" not in str(safe)
assert "Test Student" not in str(safe)
assert "Computer Science" in str(safe)

print("All sanitizer tests passed!")
