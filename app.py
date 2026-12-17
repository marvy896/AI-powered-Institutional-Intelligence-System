
import streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from src.auth import initialize_auth_db, authenticate_user, has_permission

# =========================================================
# AI-IIS AUTHENTICATION INTERFACE
# =========================================================

def login_screen():
    """
    Render the AI-IIS login page.
    """

    st.markdown(
        """
        <div style="text-align:center; padding-top:50px;">
            <h1>AI-IIS</h1>
            <h3>AI-Powered Institutional Intelligence System</h3>
            <p>Institute of Management and Technology, Enugu</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")

    col1, col2, col3 = st.columns([1, 1.2, 1])

    with col2:

        with st.form("ai_iis_login_form"):

            st.subheader("Sign in")

            username = st.text_input(
                "Username",
                placeholder="Enter your username",
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
            )

            submitted = st.form_submit_button(
                "Login",
                use_container_width=True,
            )

            if submitted:

                conn = get_connection()
                try:
                    user = authenticate_user(
                        conn,
                        username,
                        password,
                    )
                finally:
                    conn.close()

                if user:

                    st.session_state["authenticated"] = True
                    st.session_state["current_user"] = user

                    st.success("Login successful.")

                    st.rerun()

                else:

                    st.error(
                        "Invalid username or password, "
                        "or your account has been disabled."
                    )

load_dotenv()

from src.database import get_connection, initialize_database
from src.importer import import_workbook
from src.analytics import (
    load_results,
    enrich_results,
    student_performance,
    course_performance,
    departmental_performance,
    operational_summary,
    at_risk_students,
    refresh_stored_grades,
    NBTE_GRADING_SCALE,
)
from src.institutional import (
    executive_metrics,
    result_status_summary,
    result_coverage,
    missing_result_details,
)
from src.predictive import load_semester_outcomes, train_and_predict
from src.decision_support import (
    collect_evidence,
    answer_question,
    classify_question_intent,
    build_management_report,
    enhance_report_with_llm,
)


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="AI-IIS | Kene's Institutional Intelligence",
    page_icon="🎓",
    layout="wide",
)

initialize_database()

# =========================================================
# AUTHENTICATION GATE
# =========================================================

auth_conn = get_connection()
try:
    initialize_auth_db(auth_conn)
finally:
    auth_conn.close()

if not st.session_state.get("authenticated", False):
    login_screen()
    st.stop()
# ==========================================
# USER SESSION & LOGOUT
# ==========================================

current_user = st.session_state.get("current_user", {})
current_role = current_user.get("role", "")

with st.sidebar:
    st.markdown("---")
    st.write(f"👤 User: {current_user.get('username', 'Unknown')}")
    st.write(f"🔐 Role: {current_role.replace('_', ' ').title()}")

    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.clear()
        st.rerun()

st.title("🎓 AI-IIS | Institutional Intelligence System")

st.caption(
    "Institute of Management and Technology, Enugu "
    "· Institutional analytics prototype"
)


if (has_permission(current_user, "import_academic_data") or has_permission(current_user, "edit_result_records")):
    # ============================================================
    # 2. SIDEBAR: DATA MANAGEMENT
    # ============================================================

    with st.sidebar:
        st.header("Data management")

        uploaded_file = st.file_uploader(
            "Upload institutional Excel workbook",
            type=["xlsx"],
        )

        if uploaded_file is not None and st.button(
            "Import workbook",
            type="primary",
            use_container_width=True,
        ):
            try:
                imported = import_workbook(uploaded_file)

                st.success("Workbook imported successfully.")

                for sheet, count in imported.items():
                    st.write(f"{sheet}: {count} rows")

                st.rerun()

            except Exception as exc:
                st.error(f"Import failed: {exc}")

        st.divider()

        if st.button(
            "Recalculate stored grades",
            use_container_width=True,
        ):
            try:
                with get_connection() as conn:
                    count = refresh_stored_grades(conn)

                st.success(
                    f"Updated grades for {count} result records."
                )

                st.rerun()

            except Exception as exc:
                st.error(f"Could not recalculate grades: {exc}")

        st.caption(
            "Academic calculations are provisional until "
            "IMT's approved regulations are configured."
        )



# ============================================================
# 3. DATABASE CONNECTION AND FILTERS
# ============================================================
if current_role in {"admin", "management", "data_officer"}:
    with get_connection() as conn:

        metrics = executive_metrics(conn)

        sessions = pd.read_sql_query(
            """
            SELECT session_name
            FROM academic_sessions
            ORDER BY session_name DESC
            """,
            conn,
        )["session_name"].tolist()

        departments = pd.read_sql_query(
            """
            SELECT department_name
            FROM departments
            ORDER BY department_name
            """,
            conn,
        )["department_name"].tolist()

        session_filter = None
        dept_filter = None

        if (
            has_permission(current_user, "view_executive_overview")
            or has_permission(current_user, "view_result_operations")
        ):
            selected_session = st.sidebar.selectbox(
                "Academic session",
                ["All sessions"] + sessions,
            )

            selected_department = st.sidebar.selectbox(
                "Department",
                ["All departments"] + departments,
            )

            session_filter = (
                None
                if selected_session == "All sessions"
                else selected_session
            )

            dept_filter = (
                None
                if selected_department == "All departments"
                else selected_department
            )


        # ========================================================
        # 4. ANALYTICS
        # ========================================================

        raw = load_results(conn)

        filtered = raw.copy()

        if session_filter:
            filtered = filtered[
                filtered["session_name"] == session_filter
            ]

        if dept_filter:
            filtered = filtered[
                filtered["department_name"] == dept_filter
            ]

        enriched = enrich_results(filtered)

        semester_perf = student_performance(raw)

        if session_filter:
            semester_perf = semester_perf[
                semester_perf["session_name"] == session_filter
            ]

        if dept_filter:
            semester_perf = semester_perf[
                semester_perf["department_name"] == dept_filter
            ]

        course_perf = course_performance(filtered)

        dept_perf = departmental_performance(filtered)

        risk = at_risk_students(raw)

        if session_filter:
            risk = risk[
                risk["session_name"] == session_filter
            ]

        if dept_filter:
            risk = risk[
                risk["department_name"] == dept_filter
            ]

        coverage = result_coverage(
            conn,
            session_filter,
            dept_filter,
        )

        status_df = result_status_summary(
            conn,
            session_filter,
            dept_filter,
        )

        missing_df = missing_result_details(
            conn,
            session_filter,
            dept_filter,
        )

        ops = operational_summary(conn)

        semester_outcomes = load_semester_outcomes(conn)

        ml_result = train_and_predict(semester_outcomes)

if st.session_state.get("authenticated", False):
    # Dashboard content for the authenticated user.

    # ========================================================
    # 5. EXECUTIVE SNAPSHOT
    # ========================================================

    if has_permission(current_user, "view_executive_overview"):
        st.subheader("Executive snapshot")

        metric_cols = st.columns(4)

        metric_cols[0].metric(
            "Total students",
            f"{metrics['students']:,}",
            help="All student records in the database",
        )

        metric_cols[1].metric(
            "Active students",
            f"{metrics['active_students']:,}",
        )

        metric_cols[2].metric(
            "Academic staff",
            f"{metrics['staff']:,}",
        )

        metric_cols[3].metric(
            "Departments",
            f"{metrics['departments']:,}",
        )

        metric_cols = st.columns(4)

        metric_cols[0].metric(
            "Programmes",
            f"{metrics['programmes']:,}",
        )

        metric_cols[1].metric(
            "Courses",
            f"{metrics['courses']:,}",
        )

        metric_cols[2].metric(
            "Course registrations",
            f"{metrics['registrations']:,}",
        )

        metric_cols[3].metric(
            "All result records",
            f"{metrics['results']:,}",
        )



    # ========================================================
    # 6. APPLICATION TABS
    # ========================================================

    # Render only role-authorized tabs. HOD and lecturer workspaces
    # remain scoped placeholders until department/course filtering is added.
    tab_permission_map = [
        ("Executive overview", "view_executive_overview"),
        ("Academic performance", "view_academic_performance"),
        ("Students & early warning", "view_student_early_warning"),
        ("Course & department", "view_course_department"),
        ("Result operations", "view_result_operations"),
        ("Machine learning", "view_machine_learning"),
        ("AI decision support", "use_ai_decision_support"),
        ("Grading configuration", "manage_grading_configuration"),
    ]

    tab_labels = [
        label
        for label, permission in tab_permission_map
        if has_permission(current_user, permission)
    ]

    # Department and lecturer workspaces are placeholders until their
    # data-level filters and assignment relationships are implemented.
    if current_role == "hod":
        tab_labels = ["Department workspace"]
    elif current_role == "lecturer":
        tab_labels = ["Lecturer workspace"]

    tabs = st.tabs(tab_labels)
    tab_by_name = dict(zip(tab_labels, tabs))

    if current_role == "hod":
        with tab_by_name["Department workspace"]:
            st.info("Department-specific analytics will be enabled after department-level data filtering is implemented. Institution-wide student records are not displayed here.")
    elif current_role == "lecturer":
        with tab_by_name["Lecturer workspace"]:
            st.info("Assigned-course analytics will be enabled after lecturer-course assignments and course-level data filtering are implemented. Institution-wide student records are not displayed here.")


    # ========================================================
    # TAB 1: EXECUTIVE OVERVIEW
    # ========================================================

    if "Executive overview" in tab_by_name:
        with tab_by_name["Executive overview"]:

            st.subheader(
                "Institutional result processing overview"
            )

            if status_df.empty:

                st.info(
                    "No result records found for the selected filters."
                )

            else:

                left, right = st.columns(2)

                with left:

                    st.plotly_chart(
                        px.bar(
                            status_df,
                            x="status",
                            y="result_records",
                            title="Result records by processing status",
                            text="result_records",
                        ),
                        use_container_width=True,
                    )

                with right:

                    if not coverage.empty:

                        totals = (
                            coverage[
                                ["results_entered", "missing_results"]
                            ]
                            .sum()
                            .rename_axis("coverage")
                            .reset_index(name="records")
                        )

                        totals["coverage"] = totals["coverage"].map({
                            "results_entered": "Result entered",
                            "missing_results": "Missing result",
                        })

                        st.plotly_chart(
                            px.pie(
                                totals,
                                names="coverage",
                                values="records",
                                hole=.5,
                                title=(
                                    "Result entry coverage against "
                                    "course registrations"
                                ),
                            ),
                            use_container_width=True,
                        )

            if not coverage.empty:

                st.subheader("Departmental result coverage")

                st.dataframe(
                    coverage,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.info(
                    "No course registrations found for the selected "
                    "filters. Coverage requires course registration records."
                )



    # ========================================================
    # TAB 2: ACADEMIC PERFORMANCE
    # ========================================================

    if "Academic performance" in tab_by_name:
        with tab_by_name["Academic performance"]:

            st.subheader("Academic performance overview")

            if enriched.empty:

                st.info(
                    "No approved or published results match "
                    "the selected filters."
                )

            else:

                passes = int(
                    (enriched["outcome"] == "Pass").sum()
                )

                fails = int(
                    (enriched["outcome"] == "Fail").sum()
                )

                pass_rate = passes / len(enriched) * 100

                avg_score = enriched["total_score"].mean()

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Assessed students",
                    f"{enriched['student_id'].nunique():,}",
                )

                c2.metric(
                    "Pass rate",
                    f"{pass_rate:.1f}%",
                )

                c3.metric(
                    "Average score",
                    f"{avg_score:.1f}/100",
                )

                left, right = st.columns(2)

                with left:

                    st.plotly_chart(
                        px.pie(
                            names=["Pass", "Fail"],
                            values=[passes, fails],
                            hole=.55,
                            title="Pass and failure distribution",
                        ),
                        use_container_width=True,
                    )

                with right:

                    grades = (
                        enriched["grade"]
                        .value_counts()
                        .reindex(
                            ["A", "AB", "B", "BC", "C", "CD", "D", "E", "F"],
                            fill_value=0,
                        )
                        .rename_axis("Grade")
                        .reset_index(name="Records")
                    )

                    st.plotly_chart(
                        px.bar(
                            grades,
                            x="Grade",
                            y="Records",
                            title="Grade distribution",
                        ),
                        use_container_width=True,
                    )



    # ========================================================
    # TAB 3: STUDENTS AND EARLY WARNING
    # ========================================================

    if "Students & early warning" in tab_by_name:
        with tab_by_name["Students & early warning"]:

            st.subheader(
                "Student performance and academic early warning"
            )

            if semester_perf.empty:

                st.info("No student performance data available.")

            else:

                st.caption(
                    "CGPA aggregates approved/published attempts. "
                    "Repeat-course replacement rules are not configured; "
                    "do not treat this as an official transcript calculation."
                )

                st.dataframe(
                    semester_perf,
                    use_container_width=True,
                    hide_index=True,
                )

            st.subheader(
                "Students flagged for academic attention"
            )

            st.caption(
                "Rule-based screening: semester GPA below 2.00 or "
                "at least two failed courses. This is not a validated "
                "prediction of failure or dropout."
            )

            if risk.empty:

                st.success(
                    "No students meet the current screening thresholds."
                )

            else:

                st.dataframe(
                    risk[
                        [
                            "registration_number",
                            "student_name",
                            "department_name",
                            "session_name",
                            "semester",
                            "gpa",
                            "failed_courses",
                            "risk_reason",
                        ]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )



    # ========================================================
    # TAB 4: COURSE AND DEPARTMENT
    # ========================================================

    if "Course & department" in tab_by_name:
        with tab_by_name["Course & department"]:

            st.subheader("Course-level performance")

            if course_perf.empty:

                st.info("No course analytics available.")

            else:

                st.dataframe(
                    course_perf,
                    use_container_width=True,
                    hide_index=True,
                )

                st.plotly_chart(
                    px.bar(
                        course_perf,
                        x="course_code",
                        y="pass_rate",
                        color="department_name",
                        hover_data=[
                            "course_title",
                            "students_assessed",
                        ],
                        title="Course pass rate (%)",
                        barmode="group",
                    ),
                    use_container_width=True,
                )

            st.subheader("Departmental comparison")

            if dept_perf.empty:

                st.info("No departmental analytics available.")

            else:

                st.dataframe(
                    dept_perf,
                    use_container_width=True,
                    hide_index=True,
                )

                st.plotly_chart(
                    px.bar(
                        dept_perf,
                        x="department_name",
                        y="pass_rate",
                        title="Departmental pass rate (%)",
                        text="pass_rate",
                    ),
                    use_container_width=True,
                )



    # ========================================================
    # TAB 5: RESULT OPERATIONS
    # ========================================================

    if "Result operations" in tab_by_name:
        with tab_by_name["Result operations"]:

            st.subheader(
                "Result processing and accountability"
            )

            st.markdown(
                "Result records and result submissions are different "
                "datasets. The tables below report each separately."
            )

            st.write("**Student-course result status**")

            if status_df.empty:

                st.info("No result records found.")

            else:

                st.dataframe(
                    status_df,
                    use_container_width=True,
                    hide_index=True,
                )

            st.write("**Departmental course submission register**")

            if ops.empty:

                st.info(
                    "No result-submission tracking records found. "
                    "Populate the Result_Submissions worksheet to "
                    "monitor lecturer/HOD submission workflows."
                )

            else:

                st.dataframe(
                    ops,
                    use_container_width=True,
                    hide_index=True,
                )

            st.write(
                "**Registered courses with no result record**"
            )

            if missing_df.empty:

                st.success(
                    "No missing result records were found among "
                    "the filtered course registrations."
                )

            else:

                st.warning(
                    f"{len(missing_df):,} registered course records "
                    "have no corresponding result record."
                )

                st.dataframe(
                    missing_df,
                    use_container_width=True,
                    hide_index=True,
                )

                st.download_button(
                    "Download missing-results report (CSV)",
                    missing_df.to_csv(index=False).encode("utf-8"),
                    file_name="ai_iis_missing_results.csv",
                    mime="text/csv",
                )



    # ========================================================
    # TAB 6: MACHINE LEARNING
    # ========================================================

    if "Machine learning" in tab_by_name:
        with tab_by_name["Machine learning"]:

            st.subheader(
                "Experimental student academic-risk prediction"
            )

            st.markdown(
                "The model learns from a student's **previous observed "
                "semester** and estimates the likelihood of meeting the "
                "academic-risk definition in the next observed semester."
            )

            st.info(
                "Risk definition for this prototype: semester GPA below "
                "2.00 OR at least two failed courses. Features exclude "
                "gender and use prior-semester academic performance only."
            )

            st.metric(
                "Historical student-semester transitions",
                f"{ml_result['training_rows']:,}",
            )

            st.metric(
                "Students represented in training history",
                f"{ml_result['students']:,}",
            )

            if ml_result["status"] != "trained":

                st.warning(ml_result["message"])

                st.write(
                    "Current target distribution:",
                    ml_result["class_counts"] or "Not available",
                )

            else:

                st.success(ml_result["message"])

                model_metrics = ml_result["metrics"]

                cols = st.columns(5)

                cols[0].metric(
                    "Accuracy",
                    f"{model_metrics['accuracy']:.1%}",
                )

                cols[1].metric(
                    "Precision",
                    f"{model_metrics['precision']:.1%}",
                )

                cols[2].metric(
                    "Recall",
                    f"{model_metrics['recall']:.1%}",
                )

                cols[3].metric(
                    "F1 score",
                    f"{model_metrics['f1']:.1%}",
                )

                cols[4].metric(
                    "ROC-AUC",
                    (
                        f"{model_metrics['roc_auc']:.3f}"
                        if model_metrics["roc_auc"] is not None
                        else "N/A"
                    ),
                )

                st.caption(
                    f"Evaluation used a student-level holdout of "
                    f"{model_metrics['test_students']} students to reduce "
                    "leakage between a student's historical semesters."
                )

                cm = pd.DataFrame(
                    model_metrics["confusion_matrix"],
                    index=[
                        "Actual not at risk",
                        "Actual at risk",
                    ],
                    columns=[
                        "Predicted not at risk",
                        "Predicted at risk",
                    ],
                )

                st.write("**Confusion matrix**")

                st.dataframe(
                    cm,
                    use_container_width=True,
                )

                st.write(
                    "**Latest-record screening for the next observed semester**"
                )

                predictions = ml_result["predictions"]

                if predictions.empty:

                    st.info(
                        "No eligible student records are available for screening."
                    )

                else:

                    st.dataframe(
                        predictions[
                            [
                                "registration_number",
                                "student_name",
                                "department_name",
                                "session_name",
                                "gpa",
                                "failed_courses",
                                "predicted_risk_probability",
                                "risk_band",
                            ]
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )

                    csv = predictions.to_csv(
                        index=False
                    ).encode("utf-8")

                    st.download_button(
                        "Download experimental risk screening (CSV)",
                        csv,
                        "ai_iis_experimental_student_risk.csv",
                        "text/csv",
                    )

            st.warning(
                "This is an experimental screening model, not a validated "
                "prediction of failure, withdrawal or dropout. Do not use it "
                "to deny progression, scholarships or other student "
                "opportunities. Validate with larger multi-year records, "
                "academic staff review and institution-approved policy "
                "before operational decisions."
            )



    # ========================================================
    # TAB 7: AI DECISION SUPPORT WITH CONVERSATION MEMORY
    # ========================================================

    if "AI decision support" in tab_by_name:
        with tab_by_name["AI decision support"]:

            st.subheader(
                "AI-powered institutional decision support"
            )

            st.markdown(
                "Ask questions about institutional records. "
                "Answers are calculated from the local AI-IIS database; "
                "unsupported questions are not guessed."
            )

            st.caption(
                "Conversation history is maintained during the "
                "active Streamlit session."
            )

            # ----------------------------------------------------
            # INITIALISE CONVERSATION MEMORY
            # ----------------------------------------------------

            if "ai_iis_conversation" not in st.session_state:
                st.session_state["ai_iis_conversation"] = []

            evidence = collect_evidence(conn)

            # ----------------------------------------------------
            # QUESTION INPUT
            # ----------------------------------------------------

            question = st.text_input(
                "Ask an institutional question",
                placeholder=(
                    "e.g. Which departments have the lowest pass rates?"
                ),
                key="decision_support_question",
            )

            col1, col2 = st.columns([3, 1])

            with col1:

                analyse_clicked = st.button(
                    "Analyse question",
                    type="primary",
                    use_container_width=True,
                    key="analyse_institutional_question",
                )

            with col2:

                clear_clicked = st.button(
                    "Clear conversation",
                    use_container_width=True,
                    key="clear_ai_iis_conversation",
                )

            # ----------------------------------------------------
            # CLEAR CONVERSATION
            # ----------------------------------------------------

            if clear_clicked:

                st.session_state["ai_iis_conversation"] = []

                st.success("Conversation history cleared.")

            # ----------------------------------------------------
            # PROCESS QUESTION
            # ----------------------------------------------------

            if analyse_clicked:

                if not question.strip():

                    st.warning(
                        "Please enter an institutional question."
                    )

                else:

                    detected_intent = classify_question_intent(
                        question
                    )

                    response = answer_question(
                        question,
                        evidence,
                    )

                    # Store the question and its database-grounded answer.
                    st.session_state[
                        "ai_iis_conversation"
                    ].append({
                        "question": question,
                        "intent": detected_intent,
                        "answer": response["answer"],
                        "title": response["title"],
                        "basis": response["basis"],
                        "table": response["table"].copy(),
                    })

            # ----------------------------------------------------
            # DISPLAY CONVERSATION HISTORY
            # ----------------------------------------------------

            st.divider()

            st.subheader("Conversation history")

            conversation = st.session_state[
                "ai_iis_conversation"
            ]

            if not conversation:

                st.info(
                    "No questions have been asked yet. "
                    "Start by asking an institutional question."
                )

            else:

                for index, turn in enumerate(conversation):

                    with st.chat_message("user"):

                        st.write(turn["question"])

                    with st.chat_message("assistant"):

                        st.markdown(
                            f"### {turn['title']}"
                        )

                        st.caption(
                            f"Detected category: {turn['intent']}"
                        )

                        st.write(turn["answer"])

                        st.caption(
                            f"Evidence: {turn['basis']}"
                        )

                        if not turn["table"].empty:

                            with st.expander(
                                "View supporting institutional data"
                            ):

                                st.dataframe(
                                    turn["table"],
                                    use_container_width=True,
                                    hide_index=True,
                                )

                                st.download_button(
                                    "Download supporting data (CSV)",
                                    turn["table"].to_csv(
                                        index=False
                                    ).encode("utf-8"),
                                    file_name=(
                                        f"ai_iis_evidence_{index + 1}.csv"
                                    ),
                                    mime="text/csv",
                                    key=(
                                        f"download_decision_support_{index}"
                                    ),
                                )

            # ----------------------------------------------------
            # MANAGEMENT INTELLIGENCE REPORT
            # ----------------------------------------------------

            st.divider()

            st.subheader("Management intelligence report")

            st.caption(
                "The report uses aggregate institutional evidence. "
                "Optional AI wording enhancement sends sanitized "
                "aggregate evidence, not student names or registration "
                "numbers, to OpenRouter."
            )

            base_report = build_management_report(evidence)

            if st.button(
                "Generate management report",
                key="generate_management_report",
            ):

                st.session_state[
                    "ai_iis_management_report"
                ] = base_report

                st.session_state[
                    "ai_iis_report_note"
                ] = (
                    "Evidence-based report generated locally "
                    "from the current database."
                )

            if st.button(
                "Enhance report wording with AI",
                key="enhance_management_report",
            ):

                enhanced, note = enhance_report_with_llm(
                    evidence
                )

                st.session_state[
                    "ai_iis_management_report"
                ] = enhanced

                st.session_state[
                    "ai_iis_report_note"
                ] = note

            report_text = st.session_state.get(
                "ai_iis_management_report"
            )

            if report_text:

                st.success(
                    st.session_state.get(
                        "ai_iis_report_note",
                        "Report ready.",
                    )
                )

                st.markdown(report_text)

                st.download_button(
                    "Download management report (Markdown)",
                    report_text.encode("utf-8"),
                    file_name=(
                        "ai_iis_institutional_intelligence_report.md"
                    ),
                    mime="text/markdown",
                    key="download_management_report",
                )

            st.info(
                "Optional AI enhancement requires an OpenRouter API key "
                "in your local .env file. Without a key, database-grounded "
                "questions and locally generated reports remain available."
            )



    # ========================================================
    # TAB 8: GRADING CONFIGURATION
    # ========================================================

    if "Grading configuration" in tab_by_name:
        with tab_by_name["Grading configuration"]:

            st.subheader("Prototype grading configuration")

            st.dataframe(
                pd.DataFrame(
                    NBTE_GRADING_SCALE,
                    columns=[
                        "Minimum score",
                        "Maximum score",
                        "Grade",
                        "Grade point",
                    ],
                ),
                use_container_width=True,
                hide_index=True,
            )

            st.markdown("**Diploma classification**")

            st.dataframe(
                pd.DataFrame([
                    {
                        "Minimum CGPA": 3.50,
                        "Maximum CGPA": 4.00,
                        "Classification": "Distinction",
                    },
                    {
                        "Minimum CGPA": 3.00,
                        "Maximum CGPA": 3.49,
                        "Classification": "Upper Credit",
                    },
                    {
                        "Minimum CGPA": 2.50,
                        "Maximum CGPA": 2.99,
                        "Classification": "Lower Credit",
                    },
                    {
                        "Minimum CGPA": 2.00,
                        "Maximum CGPA": 2.49,
                        "Classification": "Pass",
                    },
                    {
                        "Minimum CGPA": 0.00,
                        "Maximum CGPA": 1.99,
                        "Classification": "Fail",
                    },
                ]),
                use_container_width=True,
                hide_index=True,
            )

            st.warning(
                "This is a configurable prototype model, not confirmation "
                "of IMT's current approved grading policy. Confirm score "
                "weighting, grading bands, repeat-course treatment and "
                "progression rules before official use."
            )



# ============================================================
# 7. APPLICATION FOOTER
# ============================================================

st.divider()

st.caption(
    "AI-IIS · Institutional intelligence, "
    "predictive analytics and evidence-grounded decision support."
)
