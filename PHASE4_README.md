# AI-IIS Phase 4 — Experimental Machine Learning

## What's new
- `src/predictive.py` builds student-semester outcomes from approved/published results.
- It uses only the immediately preceding observed semester to predict the next observed semester's academic-risk label.
- Risk label: GPA below 2.00 OR at least two failed courses.
- Logistic Regression pipeline with median/mode imputation, scaling, one-hot encoding and class weighting.
- Student-level holdout evaluation to reduce leakage from the same student's records appearing in both train and test sets.
- Streamlit tab for metrics, confusion matrix, latest-record screening and CSV export.
- No gender feature is used.

## Install / update
1. Stop Streamlit (`Ctrl+C`).
2. Back up your existing `data/ai_iis.db`.
3. Extract this package over the existing project folder. Keep your existing `data` folder and database; this ZIP intentionally does not include or replace the database.
4. Activate the same virtual environment you used for Phase 3.
5. Install dependencies if needed:
   `pip install -r requirements.txt`
6. Run:
   `streamlit run app.py`

## Model interpretation and limitations
This is an experimental academic screening model, not a validated prediction of failure, withdrawal or dropout. It predicts the prototype outcome definition for the next observed semester, not a student's final qualification. Evaluation uses one deterministic 25% student-group holdout; reported scores are not proof of future performance. Small or synthetic datasets can produce misleadingly optimistic results. Validate using larger multi-year institutional records, time-based external validation, documented IMT regulations, staff review and fairness checks before operational use. Do not use predictions as the sole basis for progression, scholarship, disciplinary or other high-impact decisions.

## Tests
Run from the project root:
`python -m unittest tests_phase2.py tests_phase4.py -v`
