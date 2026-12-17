
import os
from unittest.mock import MagicMock, patch

import pandas as pd

from src.decision_support import enhance_report_with_llm


# --------------------------------------------------
# 1. Create simulated institutional evidence
# --------------------------------------------------

sample_evidence = {
    "generated_at": "2026-11-23 10:00",

    "metrics": {
        "students": 100,
        "active_students": 95,
        "staff": 15,
        "departments": 5,
        "programmes": 10,
        "courses": 160,
        "registrations": 1200,
        "results": 1178,
    },

    "result_records_assessed": 1178,
    "pass_rate": 78.5,
    "average_score": 64.2,
    "students_assessed": 100,
    "students_screened_at_risk": 12,
    "missing_result_records": 22,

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

    "result_status": pd.DataFrame([
        {
            "status": "Published",
            "result_records": 100,
        }
    ]),

    # Sensitive student-level information
    "risk_screening": pd.DataFrame([
        {
            "student_name": "PRIVACY_CANARY_STUDENT",
            "registration_number": "PRIVACY_CANARY_ID",
            "gpa": 1.5,
        }
    ]),

    "missing_results": pd.DataFrame([
        {
            "student_name": "PRIVACY_CANARY_STUDENT",
            "registration_number": "PRIVACY_CANARY_ID",
            "course_code": "CSC101",
        }
    ]),
}


# --------------------------------------------------
# 2. Mock the OpenRouter response
# --------------------------------------------------

mock_client = MagicMock()

mock_client.chat.completions.create.return_value = (
    MagicMock(
        choices=[
            MagicMock(
                message=MagicMock(
                    content="Mock institutional intelligence report."
                )
            )
        ]
    )
)


# --------------------------------------------------
# 3. Intercept the API request
# --------------------------------------------------

with patch.dict(
    os.environ,
    {
        "OPENROUTER_API_KEY": "test-key-not-real",
        "OPENROUTER_MODEL": "openai/gpt-4o-mini",
    },
):

    with patch(
        "openai.OpenAI",
        return_value=mock_client,
    ):

        report, status = enhance_report_with_llm(
            sample_evidence
        )


# --------------------------------------------------
# 4. Inspect the outgoing payload
# --------------------------------------------------

assert mock_client.chat.completions.create.called, (
    "The mocked OpenRouter API was not called."
)

request_arguments = (
    mock_client.chat.completions.create.call_args.kwargs
)

messages = request_arguments["messages"]

outgoing_payload = messages[1]["content"]

print("\nOUTGOING API PAYLOAD:")
print(outgoing_payload)


# --------------------------------------------------
# 5. Privacy verification
# --------------------------------------------------

print("\nSECURITY VERIFICATION:")

assert "PRIVACY_CANARY_STUDENT" not in outgoing_payload
assert "PRIVACY_CANARY_ID" not in outgoing_payload
assert "registration_number" not in outgoing_payload
assert "risk_screening" not in outgoing_payload
assert "missing_results" not in outgoing_payload

print("PASS: Student names excluded.")
print("PASS: Registration numbers excluded.")
print("PASS: Individual risk records excluded.")
print("PASS: Missing-result student records excluded.")


# --------------------------------------------------
# 6. Aggregate evidence verification
# --------------------------------------------------

assert "Computer Science" in outgoing_payload
assert "78.5" in outgoing_payload
assert "100" in outgoing_payload

print("PASS: Approved aggregate evidence included.")


# --------------------------------------------------
# 7. Small-group suppression verification
# --------------------------------------------------

assert "Business Administration" not in outgoing_payload

print("PASS: Department with fewer than five assessed students excluded.")


# --------------------------------------------------
# 8. Verify mocked response
# --------------------------------------------------

assert report == "Mock institutional intelligence report."

assert "OpenRouter" in status

print("\nALL OUTGOING PAYLOAD SECURITY TESTS PASSED!")
print("No real request was sent to OpenRouter.")
