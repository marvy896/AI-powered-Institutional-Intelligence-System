# AI-IIS Phase 5 — AI-Powered Institutional Decision Support

## What's new
- A new **AI decision support** tab in the Streamlit application.
- Natural-language question routing for institutional overview, departmental performance, low-performing courses, missing result records, academic-attention screening and result processing status.
- Every supported answer is calculated from the local SQLite database and displays its evidence basis.
- Supporting data can be downloaded as CSV.
- A management intelligence report can be generated locally and downloaded as Markdown.
- Optional OpenAI-powered report wording enhancement. Only aggregate report text is sent; student names and registration numbers are not included in the report payload.
- The system remains usable without an API key: local question answering and local report generation do not require an external AI service.

## Update instructions
1. Stop Streamlit with `Ctrl+C`.
2. Back up `data/ai_iis.db`.
3. Extract this package over the existing project folder, replacing updated application files.
4. Keep your existing `data` folder and database. This package does not include or replace the database.
5. Activate your existing virtual environment.
6. Install/update dependencies:
   `pip install -r requirements.txt`
7. Start the app:
   `streamlit run app.py`

## Optional AI report wording enhancement
1. Copy `.env.example` to `.env` if you do not already have a `.env` file.
2. Add your own API key to `OPENAI_API_KEY` and set `OPENAI_MODEL` if desired.
3. Restart Streamlit.
4. Use **Enhance report wording with AI** in the AI decision support tab.

Do not commit `.env` or share your API key. Without a key, use **Generate management report** for a local evidence-based report.

## Supported example questions
- How many students and staff are in the institution?
- Which departments have the highest pass rates?
- Which departments have the lowest pass rates?
- Which courses have the lowest pass rates?
- Which students are flagged for academic attention?
- How many registered courses have missing results?
- What is the result processing status?

## Important limitations
- This is a prototype intent router, not an unrestricted SQL chatbot. It answers supported question categories and tells the user when it cannot interpret a question.
- Counts and rates depend on the completeness and correctness of imported data.
- Result-record status is not the same as lecturer/HOD submission tracking.
- Rule-based academic-attention screening is not a validated prediction of failure, withdrawal or dropout.
- The prototype grading scale and GPA rules must be checked against IMT's approved regulations before official use.
- AI-generated wording must not invent causes or institutional facts. Verify reports before circulation or management decisions.
