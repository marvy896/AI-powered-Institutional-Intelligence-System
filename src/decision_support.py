"""
Phase 5: Evidence-grounded institutional decision support.

All answers are computed from the local SQLite database. Optional LLM
report enhancement sends only allowlisted aggregate evidence. Student names,
IDs, individual student performance, risk records, and missing-result details
are excluded from the external AI payload.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from src.analytics import (
    load_results,
    enrich_results,
    student_performance,
    at_risk_students,
    course_performance,
    departmental_performance,
)

from src.institutional import (
    executive_metrics,
    result_coverage,
    result_status_summary,
    missing_result_details,
)

load_dotenv()


# ============================================================
# 1. PRIVACY SANITIZER
# ============================================================

def sanitize_evidence_for_llm(evidence: dict[str, Any]) -> dict[str, Any]:
    """
    Create an allowlisted aggregate-only package for external AI.

    Only explicitly approved scalar fields, metric fields, tables,
    and table columns can be included.

    Student-level tables are never included.
    Small groups below 5 are suppressed.
    """

    safe: dict[str, Any] = {}

    table_columns = {
        "department_performance": {
            "department_name",
            "students_assessed",
            "pass_rate",
            "average_score",
        },
        "course_performance": {
            "course_code",
            "course_title",
            "students_assessed",
            "pass_rate",
            "average_score",
        },
        "department_coverage": {
            "department_name",
            "registered_students",
            "result_records",
            "missing_results",
            "coverage_rate",
        },
        "result_status": {
            "status",
            "result_records",
        },
    }

    def suppress_count(value: Any) -> Any:
        """Suppress numeric counts smaller than five."""

        if value is None:
            return None

        try:
            numeric_value = float(value)

            if numeric_value < 5:
                return "Suppressed (<5)"

            if numeric_value.is_integer():
                return int(numeric_value)

            return numeric_value

        except (TypeError, ValueError, OverflowError):
            return "Suppressed"

    # Institutional metrics
    metrics = evidence.get("metrics")

    if isinstance(metrics, dict):
        safe["metrics"] = {}

        for key, value in metrics.items():
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
            ):
                safe["metrics"][key] = suppress_count(value)

    # Approved scalar fields
    allowed_scalars = {
        "generated_at",
        "result_records_assessed",
        "pass_rate",
        "average_score",
        "students_assessed",
        "students_screened_at_risk",
        "missing_result_records",
    }

    count_fields = {
        "result_records_assessed",
        "students_assessed",
        "students_screened_at_risk",
        "missing_result_records",
    }

    for key in allowed_scalars:
        if key not in evidence:
            continue

        value = evidence[key]

        if key == "generated_at":
            safe[key] = value

        elif value is None:
            safe[key] = None

        elif key in count_fields:
            safe[key] = suppress_count(value)

        else:
            safe[key] = value

    # Approved aggregate tables
    for table_name, approved_columns in table_columns.items():

        df = evidence.get(table_name)

        if not isinstance(df, pd.DataFrame) or df.empty:
            continue

        approved_actual_columns = [
            column
            for column in df.columns
            if str(column).lower() in approved_columns
        ]

        if not approved_actual_columns:
            continue

        clean_df = df[approved_actual_columns].copy()

        # Suppress small groups
        population_columns = [
            column
            for column in clean_df.columns
            if str(column).lower() in {
                "students_assessed",
                "registered_students",
                "student_count",
                "total_students",
            }
        ]

        for population_column in population_columns:
            clean_df = clean_df[
                clean_df[population_column].notna()
                & (clean_df[population_column] >= 5)
            ]

        # Convert to JSON-compatible records
        clean_rows = []

        for row in clean_df.to_dict(orient="records"):
            clean_row = {}

            for column, value in row.items():

                if pd.isna(value):
                    value = None

                if (
                    value is not None
                    and str(column).lower() in {
                        "students_assessed",
                        "registered_students",
                        "student_count",
                        "total_students",
                        "result_records",
                        "missing_results",
                    }
                ):
                    value = suppress_count(value)

                clean_row[column] = value

            clean_rows.append(clean_row)

        if clean_rows:
            safe[table_name] = clean_rows

    return safe


# ============================================================
# 2. OPENROUTER AI REPORT ENHANCEMENT
# ============================================================

def enhance_report_with_llm(
    evidence: dict[str, Any]
) -> tuple[str, str]:
    """
    Send sanitized aggregate institutional evidence to OpenRouter.

    The local management report is always generated first and serves
    as a fallback if the API key is missing or the AI request fails.
    """

    local_report = build_management_report(evidence)

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    if not api_key:
        return (
            local_report,
            "OpenRouter API key not configured. Showing local report."
        )

    try:
        # Mandatory privacy boundary
        safe_evidence = sanitize_evidence_for_llm(evidence)

        if not isinstance(safe_evidence, dict):
            raise TypeError(
                "Sanitizer must return a dictionary."
            )

        # Serialize only sanitized evidence
        safe_payload = json.dumps(
            safe_evidence,
            indent=2,
            ensure_ascii=False,
            default=str,
        )

        from openai import OpenAI

        client = OpenAI(
            api_key=api_key,
            base_url="https://openrouter.ai/api/v1",
        )

        model = os.getenv(
            "OPENROUTER_MODEL",
            "openai/gpt-4o-mini",
        )

        response = client.chat.completions.create(
            model=model,
            temperature=0.2,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a senior institutional data analyst "
                        "supporting a Nigerian polytechnic. Analyze the "
                        "aggregate institutional evidence provided. "
                        "Produce a professional management intelligence "
                        "report with findings, interpretations, risks, "
                        "and recommendations. Use only the supplied "
                        "evidence. Do not invent figures, facts, causes, "
                        "or trends. Distinguish measured facts from "
                        "interpretations and recommendations. Respect "
                        "suppressed values and do not attempt to infer "
                        "them. Return clear Markdown."
                    ),
                },
                {
                    "role": "user",
                    "content": safe_payload,
                },
            ],
        )

        content = response.choices[0].message.content

        if content and content.strip():
            return (
                content.strip(),
                f"AI analysis completed using OpenRouter ({model}).",
            )

        return (
            local_report,
            "AI returned an empty response. Showing local report.",
        )

    except Exception as exc:
        return (
            local_report,
            f"AI enhancement failed ({type(exc).__name__}). "
            "Showing local report.",
        )


# ============================================================
# 3. COLLECT INSTITUTIONAL EVIDENCE
# ============================================================

def collect_evidence(
    conn: sqlite3.Connection
) -> dict[str, Any]:
    """
    Collect institutional evidence from the local database.

    Student-level data remains local to the application.
    """

    metrics = executive_metrics(conn)

    raw = load_results(conn)
    enriched = enrich_results(raw)

    students = student_performance(raw)
    risks = at_risk_students(raw)
    courses = course_performance(raw)
    departments = departmental_performance(raw)

    coverage = result_coverage(conn)
    statuses = result_status_summary(conn)
    missing = missing_result_details(conn)

    pass_rate = None
    average_score = None

    if not enriched.empty:
        pass_rate = round(
            float((enriched["outcome"] == "Pass").mean() * 100),
            1,
        )

        average_score = round(
            float(enriched["total_score"].mean()),
            1,
        )

    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "metrics": metrics,
        "result_records_assessed": int(len(enriched)),
        "pass_rate": pass_rate,
        "average_score": average_score,
        "students_assessed": (
            int(enriched["student_id"].nunique())
            if not enriched.empty
            else 0
        ),
        "students_screened_at_risk": (
            int(risks["student_id"].nunique())
            if not risks.empty
            else 0
        ),
        "missing_result_records": int(len(missing)),
        "department_performance": departments,
        "course_performance": courses,
        "department_coverage": coverage,
        "result_status": statuses,

        # Local-only student-level tables
        "student_performance": students,
        "risk_screening": risks,
        "missing_results": missing,
    }


# ============================================================
# 4. DATAFRAME HELPER
# ============================================================

def _table_records(
    df: pd.DataFrame,
    limit: int = 10
) -> list[dict]:
    """Convert a dataframe into a limited list of records."""

    if df is None or df.empty:
        return []

    limited = df.head(limit).copy()

    return (
        limited.astype(object)
        .where(pd.notna(limited), None)
        .to_dict(orient="records")
    )


# ============================================================
# 5A. NATURAL LANGUAGE INTENT CLASSIFICATION
# ============================================================

def classify_question_intent(question: str) -> str:
    """
    Identify the institutional analysis requested.

    Uses local keyword and phrase matching.
    No external API request is made.
    """

    q = (question or "").strip().lower()

    if not q:
        return "empty"

    # Result completeness
    if any(term in q for term in [
        "missing result",
        "outstanding result",
        "unsubmitted result",
        "result not uploaded",
        "results not uploaded",
        "result not entered",
        "no result",
        "incomplete result",
        "results yet to be uploaded",
        "results yet to be submitted",
        "student population",
        "results are yet to be uploaded",
        "result is yet to be uploaded",
        "result yet to be uploaded",
    ]):
        return "result_completeness"

    # Result processing status
    if any(term in q for term in [
        "result status",
        "processing status",
        "published result",
        "published results",
        "approved result",
        "draft result",
        "result submission status",
        "how many results have been published",
    ]):
        return "result_status"

    # Course performance
    if any(term in q for term in [
        "course performance",
        "course pass rate",
        "courses with",
        "course with",
        "highest failure",
        "highest fail",
        "lowest pass",
        "failing courses",
        "difficult courses",
        "poor course performance",
    ]):
        return "course_performance"

    # Department performance
    if any(term in q for term in [
        "department",
        "departments",
        "faculty performance",
        "best performing unit",
    ]) and any(term in q for term in [
        "performance",
        "performing",
        "pass",
        "fail",
        "failure",
        "best",
        "worst",
        "lowest",
        "highest",
        "compare",
        "comparison",
        "ranking",
    ]):
        return "department_performance"

    # Academic risk
    if any(term in q for term in [
        "at risk",
        "academic risk",
        "academic support",
        "struggling students",
        "students struggling",
        "students failing",
        "students who are failing",
        "students needing support",
        "students requiring attention",
    ]):
        return "academic_risk"

    # Result coverage
    if any(term in q for term in [
        "result coverage",
        "coverage rate",
        "results coverage",
        "percentage of results",
        "percentage of registered courses",
        "courses with results",
        "registered courses with results",
    ]):
        return "result_coverage"

    # Institutional overview
    if any(term in q for term in [
        "institutional overview",
        "institutional summary",
        "institutional picture",
        "overall performance",
        "how is the institution",
        "state of the institution",
        "institution's current position",
        "institution current position",
        "give me an overview",
        "general overview",
        "summarise the institution",
        "summarize the institution",
        "how many students",
        "student population",
        "total enrolment",
        "total enrollment",
    ]):
        return "institutional_overview"

    return "unknown"


# ============================================================
# 5B. CONTEXT-AWARE FOLLOW-UP SUPPORT
# ============================================================

def _get_previous_department_ranking(
    conversation: list[dict[str, Any]] | None,
) -> pd.DataFrame:
    """
    Retrieve the most recent department-performance table
    from the current conversation.
    """

    if not conversation:
        return pd.DataFrame()

    for turn in reversed(conversation):
        if turn.get("intent") != "department_performance":
            continue

        df = turn.get("table")

        if (
            isinstance(df, pd.DataFrame)
            and not df.empty
            and {"department_name", "pass_rate"}.issubset(df.columns)
        ):
            return df.copy()

    return pd.DataFrame()


def answer_department_follow_up(
    question: str,
    conversation: list[dict[str, Any]] | None,
) -> dict[str, Any] | None:
    """
    Resolve supported follow-ups using the previous department ranking.

    This first implementation deliberately supports a narrow set of
    follow-ups. It returns None when the reference is ambiguous or
    when the necessary evidence is unavailable.
    """

    q = (question or "").strip().lower()

    ranking = _get_previous_department_ranking(conversation)

    if ranking.empty:
        return None

    refers_to_previous_department = any(
        phrase in q
        for phrase in [
            "that department",
            "this department",
            "the department",
            "that one",
            "the same department",
            "it",
            "them",
        ]
    )

    # --------------------------------------------------------
    # FOLLOW-UP: COMPARE THE FIRST TWO DEPARTMENTS
    # --------------------------------------------------------

    comparison_request = any(term in q for term in [
        "compare",
        "comparison",
        "second-best",
        "second best",
        "runner-up",
        "next best",
    ])

    if comparison_request and refers_to_previous_department:

        # The stored table was already sorted by the original question.
        comparison = ranking.head(2).copy()

        if len(comparison) < 2:
            return {
                "title": "Departmental comparison",
                "answer": (
                    "There are not enough departmental performance "
                    "records in the previous analysis to make this "
                    "comparison."
                ),
                "table": comparison,
                "basis": (
                    "Previous database-grounded departmental "
                    "performance analysis."
                ),
            }

        first = comparison.iloc[0]
        second = comparison.iloc[1]

        difference = abs(
            float(first["pass_rate"]) - float(second["pass_rate"])
        )

        answer = (
            f"{first['department_name']} and {second['department_name']} "
            f"are the two leading entries in the previous ranking, "
            f"with observed pass rates of "
            f"{float(first['pass_rate']):.1f}% and "
            f"{float(second['pass_rate']):.1f}%, respectively. "
            f"The difference is {difference:.1f} percentage points."
        )

        if "students_assessed" in comparison.columns:
            answer += (
                f" Their assessed student counts are "
                f"{int(first['students_assessed']):,} and "
                f"{int(second['students_assessed']):,}, respectively."
            )

        answer += (
            " Interpret these figures alongside assessment counts "
            "and the scope of the previous ranking."
        )

        return {
            "title": "Comparison of departments",
            "answer": answer,
            "table": comparison,
            "basis": (
                "The first two entries in the previous departmental "
                "performance ranking."
            ),
        }

    # --------------------------------------------------------
    # FOLLOW-UP: NUMBER OF STUDENTS IN THE REFERENCED DEPARTMENT
    # --------------------------------------------------------

    asks_student_count = any(term in q for term in [
        "how many students",
        "number of students",
        "student count",
        "students assessed",
        "student population",
        "population of students",
    ])

    if asks_student_count and refers_to_previous_department:

        department = ranking.iloc[0]
        department_name = str(department["department_name"])

        if "students_assessed" not in ranking.columns:
            return {
                "title": "Departmental student count",
                "answer": (
                    f"The previous analysis identified {department_name}, "
                    "but its assessed student count is not available "
                    "in the supporting data."
                ),
                "table": pd.DataFrame([department]),
                "basis": "Previous departmental performance evidence.",
            }

        assessed_count = int(department["students_assessed"])

        asks_total_population = any(term in q for term in [
            "total enrolment",
            "total enrollment",
            "currently enrolled",
            "total population",
            "all students",
        ])

        if asks_total_population:
            answer = (
                f"The previous analysis identified {department_name}. "
                "However, its performance table reports students "
                "assessed, not total departmental enrolment. A "
                "separate enrolment query is required."
            )
        else:
            answer = (
                f"{department_name} had {assessed_count:,} students "
                "assessed in the result records used for the previous "
                "performance analysis. This is not necessarily the "
                "department's total enrolled student population."
            )

        return {
            "title": "Student assessment count by department",
            "answer": answer,
            "table": pd.DataFrame([department]),
            "basis": (
                "The students_assessed field in the previous "
                "departmental performance analysis."
            ),
        }

    return None


# ============================================================
# 5C. RULE-BASED INSTITUTIONAL QUESTION ANSWERING
# ============================================================

def answer_question(
    question: str,
    evidence: dict[str, Any],
    conversation: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Route institutional questions using local evidence.

    The optional conversation argument enables supported follow-ups.
    Existing two-argument calls remain valid.
    """

    q = (question or "").strip().lower()
    intent = classify_question_intent(question)

    empty_table = pd.DataFrame()

    # Resolve supported follow-up questions before normal routing.
    follow_up_response = answer_department_follow_up(
        question,
        conversation,
    )

    if follow_up_response is not None:
        return follow_up_response

    if intent == "empty":
        return {
            "title": "Ask an institutional question",
            "answer": (
                "Enter a question about student numbers, results, "
                "departments, courses, academic risk or result processing."
            ),
            "table": empty_table,
            "basis": "No question supplied.",
        }

    metrics = evidence["metrics"]

    # --------------------------------------------------------
    # 1. RESULT COMPLETENESS
    # --------------------------------------------------------
    if intent == "result_completeness":
        df = evidence["missing_results"].copy()

        missing_count = len(df)

        answer = (
            f"There are {missing_count:,} registered student-course "
            "records without a matching result record. These records "
            "require verification with the relevant departments. "
            "The absence of a result record does not by itself establish "
            "who caused the delay."
        )

        return {
            "title": "Missing result records",
            "answer": answer,
            "table": df,
            "basis": (
                "Compared active course registrations with matching "
                "result records in the database."
            ),
        }

    # --------------------------------------------------------
    # 2. DEPARTMENT PERFORMANCE
    # --------------------------------------------------------
    if intent == "department_performance":
        df = evidence["department_performance"].copy()

        if not df.empty and "pass_rate" in df.columns:
            ascending = any(
                word in q for word in ["lowest", "worst", "poorest"]
            )

            df = df.sort_values(
                "pass_rate",
                ascending=ascending,
            ).reset_index(drop=True)

            first = df.iloc[0]

            direction = "lowest" if ascending else "highest"

            answer = (
                f"{first['department_name']} has the {direction} "
                f"observed pass rate at {first['pass_rate']:.1f}% "
                "among departments with assessed results. Review the "
                "full table and assessment counts before drawing "
                "conclusions."
            )

        else:
            answer = (
                "There are no departmental performance records "
                "available for comparison."
            )

        return {
            "title": "Departmental academic performance",
            "answer": answer,
            "table": df,
            "basis": (
                "Calculated from approved and published result records. "
                "Pass rate is passed results divided by assessed "
                "result records."
            ),
        }

    # --------------------------------------------------------
    # 3. COURSE PERFORMANCE
    # --------------------------------------------------------
    if intent == "course_performance":
        df = evidence["course_performance"].copy()

        if not df.empty and "pass_rate" in df.columns:
            if "students_assessed" in df.columns:
                df = df[df["students_assessed"] > 0]

            highest_pass = any(
                word in q
                for word in [
                    "highest pass",
                    "best performing",
                    "best performance",
                    "highest performing",
                ]
            )

            df = df.sort_values(
                "pass_rate",
                ascending=not highest_pass,
            )

            if not df.empty:
                first = df.iloc[0]

                if highest_pass:
                    description = "highest"
                else:
                    description = "lowest"

                answer = (
                    f"The course with the {description} observed "
                    f"pass rate is {first['course_code']} – "
                    f"{first['course_title']} at "
                    f"{first['pass_rate']:.1f}% "
                )

                if "students_assessed" in df.columns:
                    answer += (
                        f"({int(first['students_assessed'])} "
                        "students assessed). "
                    )

                answer += (
                    "Consider assessment context and class size "
                    "before recommending intervention."
                )

            else:
                answer = (
                    "No course has assessed records available "
                    "for this comparison."
                )

        else:
            answer = (
                "No course performance records are currently available."
            )

        return {
            "title": "Course performance analysis",
            "answer": answer,
            "table": df,
            "basis": (
                "Course pass rates calculated from approved and "
                "published results."
            ),
        }

    # --------------------------------------------------------
    # 4. ACADEMIC RISK
    # --------------------------------------------------------
    if intent == "academic_risk":
        df = evidence["risk_screening"].copy()

        if not df.empty and "student_id" in df.columns:
            screened_count = df["student_id"].nunique()
        else:
            screened_count = len(df)

        answer = (
            f"The current rule-based screening identifies "
            f"{screened_count:,} student records for academic attention. "
            "The prototype screening rule is GPA below 2.00 or at least "
            "two failed courses. This is a screening indicator, not "
            "a validated prediction or disciplinary classification."
        )

        return {
            "title": "Students requiring academic attention",
            "answer": answer,
            "table": df,
            "basis": (
                "Rule-based screening of approved and published results "
                "using the prototype thresholds."
            ),
        }

    # --------------------------------------------------------
    # 5. RESULT PROCESSING STATUS
    # --------------------------------------------------------
    if intent == "result_status":
        df = evidence["result_status"].copy()

        if df.empty:
            answer = (
                "No result processing status records are currently "
                "available."
            )
        else:
            answer = (
                "The table shows result-record counts by processing "
                "status. Result submission tracking is stored separately "
                "and should not be inferred from result status alone."
            )

        return {
            "title": "Result processing status",
            "answer": answer,
            "table": df,
            "basis": "Grouped counts from the results table.",
        }

    # --------------------------------------------------------
    # 6. RESULT COVERAGE
    # --------------------------------------------------------
    if intent == "result_coverage":
        df = evidence.get(
            "department_coverage",
            empty_table,
        ).copy()

        if (
            not df.empty
            and "result_records" in df.columns
            and "missing_results" in df.columns
        ):
            total_results = df["result_records"].fillna(0).sum()
            total_missing = df["missing_results"].fillna(0).sum()

            total_registered = total_results + total_missing

            if total_registered > 0:
                coverage_rate = (
                    total_results / total_registered
                ) * 100

                answer = (
                    f"Institutional result coverage is approximately "
                    f"{coverage_rate:.1f}%. Out of "
                    f"{total_registered:,.0f} registered student-course "
                    f"records, {total_results:,.0f} have matching result "
                    f"records, while {total_missing:,.0f} are outstanding."
                )
            else:
                answer = (
                    "There are currently no registered student-course "
                    "records available for calculating result coverage."
                )

        else:
            answer = (
                "Departmental result coverage data is not available "
                "in the expected format. Please verify the "
                "department_coverage evidence."
            )

        return {
            "title": "Institutional result coverage",
            "answer": answer,
            "table": df,
            "basis": (
                "Calculated from departmental result records and "
                "outstanding registered student-course records."
            ),
        }

    # --------------------------------------------------------
    # 7. INSTITUTIONAL OVERVIEW
    # --------------------------------------------------------
    if intent == "institutional_overview":
        answer = (
            f"The database currently contains "
            f"{metrics['students']:,} student records, "
            f"{metrics['staff']:,} staff records, "
            f"{metrics['departments']:,} departments, "
            f"{metrics['programmes']:,} programmes, "
            f"{metrics['courses']:,} courses and "
            f"{metrics['registrations']:,} active/approved course "
            f"registrations. There are "
            f"{evidence['missing_result_records']:,} registered "
            "course records without a matching result record."
        )

        return {
            "title": "Institutional data overview",
            "answer": answer,
            "table": pd.DataFrame([metrics]),
            "basis": "Live counts from the current AI-IIS database.",
        }

    # --------------------------------------------------------
    # 8. UNSUPPORTED QUESTIONS
    # --------------------------------------------------------
    return {
        "title": "Question not recognised",
        "answer": (
            "I could not map that question to a supported institutional "
            "analysis. Try asking about institutional overview, "
            "departmental pass rates, course performance, students "
            "requiring academic attention, missing results, result "
            "processing status or result coverage."
        ),
        "table": empty_table,
        "basis": (
            "The decision-support prototype only answers supported, "
            "database-grounded question categories."
        ),
    }


# ============================================================
# 6. LOCAL MANAGEMENT REPORT
# ============================================================

def build_management_report(
    evidence: dict[str, Any]
) -> str:
    """Create an evidence-grounded management report in Markdown."""

    m = evidence["metrics"]

    lines = [
        "# AI-IIS Institutional Intelligence Report",
        f"**Generated:** {evidence['generated_at']}",
        "**Scope:** Current records in the AI-IIS prototype database",
        "",
        "## 1. Institutional data snapshot",
        f"- Student records: {m['students']:,} "
        f"(active: {m['active_students']:,})",
        f"- Staff records: {m['staff']:,}",
        f"- Departments: {m['departments']:,}; "
        f"programmes: {m['programmes']:,}; "
        f"courses: {m['courses']:,}",
        f"- Active/approved course registrations: {m['registrations']:,}",
        f"- Result records: {m['results']:,}; "
        f"assessed approved/published records: "
        f"{evidence['result_records_assessed']:,}",
        "",
        "## 2. Academic performance",
    ]

    if evidence["pass_rate"] is None:
        lines.append(
            "- No approved or published result records are available "
            "for performance calculations."
        )
    else:
        lines += [
            f"- Observed pass rate: {evidence['pass_rate']:.1f}%",
            f"- Average score: {evidence['average_score']:.1f}/100",
        ]

    lines += [
        "",
        "## 3. Result processing and data completeness",
        f"- Registered student-course records without a matching result: "
        f"{evidence['missing_result_records']:,}",
    ]

    status = evidence["result_status"]

    if not status.empty:
        lines.append("- Result-record status counts:")

        for _, row in status.iterrows():
            lines.append(
                f"  - {row['status']}: "
                f"{int(row['result_records']):,}"
            )

    lines += [
        "",
        "## 4. Academic attention screening",
        f"- Student-semester records meeting the prototype screening rule: "
        f"{evidence['students_screened_at_risk']:,}",
        "- Screening rule: GPA below 2.00 or at least two failed courses.",
        "- This is not a validated prediction of withdrawal, dropout "
        "or final qualification.",
        "",
        "## 5. Management follow-up suggestions",
        "1. Reconcile missing result records against approved course "
        "registration lists.",
        "2. Review departmental and course-level pass rates alongside "
        "student counts and assessment context.",
        "3. Refer students flagged by the screening rule for supportive "
        "academic review by authorised staff.",
        "4. Confirm IMT-approved grading, progression and result-publication "
        "policies before using calculations operationally.",
        "",
        "## 6. Interpretation and limitations",
        "This report describes the records currently present in the "
        "AI-IIS database. Missing or incomplete records may affect "
        "every rate and comparison. The system does not establish the "
        "cause of an operational delay or replace institutional "
        "verification and professional judgement.",
    ]

    return "\n".join(lines)
