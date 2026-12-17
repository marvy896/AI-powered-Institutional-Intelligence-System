"""Experimental, leakage-aware academic risk modelling for AI-IIS Phase 4.

The target is a low-performing next semester (GPA < 2.00 OR at least two
failed courses). Features use only the immediately preceding semester.
This is a screening aid, not an official academic decision.
"""
from __future__ import annotations

import sqlite3
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, confusion_matrix, roc_auc_score)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder

NUMERIC_FEATURES = [
    "previous_gpa", "previous_failed_courses", "previous_passed_courses",
    "previous_average_score", "previous_course_count", "previous_credit_units",
]
CATEGORICAL_FEATURES = ["programme_award"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "next_semester_at_risk"


def load_semester_outcomes(conn: sqlite3.Connection) -> pd.DataFrame:
    """One row per student/session, using only approved or published results."""
    return pd.read_sql_query(
        """SELECT r.student_id, s.registration_number,
                  TRIM(s.first_name || ' ' || COALESCE(s.other_names || ' ', '') || s.last_name) AS student_name,
                  d.department_name, p.award_type AS programme_award,
                  a.session_id, a.session_name, a.start_date,
                  COUNT(DISTINCT r.course_id) AS course_count,
                  SUM(c.credit_units) AS credit_units,
                  SUM(c.credit_units * CASE
                    WHEN r.total_score >= 75 THEN 4.00 WHEN r.total_score >= 70 THEN 3.50
                    WHEN r.total_score >= 65 THEN 3.25 WHEN r.total_score >= 60 THEN 3.00
                    WHEN r.total_score >= 55 THEN 2.75 WHEN r.total_score >= 50 THEN 2.50
                    WHEN r.total_score >= 45 THEN 2.25 WHEN r.total_score >= 40 THEN 2.00
                    ELSE 0.00 END) AS quality_points,
                  SUM(CASE WHEN r.total_score < 40 THEN 1 ELSE 0 END) AS failed_courses,
                  SUM(CASE WHEN r.total_score >= 40 THEN 1 ELSE 0 END) AS passed_courses,
                  AVG(r.total_score) AS average_score
           FROM results r
           JOIN students s ON s.student_id=r.student_id
           JOIN departments d ON d.department_id=s.department_id
           JOIN programmes p ON p.programme_id=s.programme_id
           JOIN courses c ON c.course_id=r.course_id
           JOIN academic_sessions a ON a.session_id=r.session_id
           WHERE r.result_status IN ('Approved','Published')
           GROUP BY r.student_id, s.registration_number, student_name,
                    d.department_name, p.award_type, a.session_id, a.session_name, a.start_date
           ORDER BY a.start_date, a.session_id""", conn
    )


def build_training_frame(semester: pd.DataFrame) -> pd.DataFrame:
    """Pair each semester with the next observed semester for the same student."""
    if semester.empty:
        return pd.DataFrame(columns=["student_id", "registration_number", "student_name",
                                     "department_name", "next_session", *FEATURES, TARGET])
    data = semester.copy()
    data["start_date"] = pd.to_datetime(data["start_date"], errors="coerce")
    data = data.sort_values(["student_id", "start_date", "session_id"])
    data["gpa"] = data["quality_points"] / data["credit_units"].replace(0, pd.NA)
    data["at_risk"] = ((data["gpa"] < 2.0) | (data["failed_courses"] >= 2)).astype(int)
    rows = []
    for student_id, group in data.groupby("student_id", sort=False):
        group = group.reset_index(drop=True)
        for i in range(1, len(group)):
            previous, current = group.iloc[i - 1], group.iloc[i]
            if pd.isna(previous["gpa"]):
                continue
            rows.append({
                "student_id": student_id,
                "registration_number": current["registration_number"],
                "student_name": current["student_name"],
                "department_name": current["department_name"],
                "next_session": current["session_name"],
                "previous_session": previous["session_name"],
                "previous_gpa": float(previous["gpa"]),
                "previous_failed_courses": int(previous["failed_courses"]),
                "previous_passed_courses": int(previous["passed_courses"]),
                "previous_average_score": float(previous["average_score"]),
                "previous_course_count": int(previous["course_count"]),
                "previous_credit_units": float(previous["credit_units"]),
                "programme_award": str(previous["programme_award"] or "Unknown"),
                TARGET: int(current["at_risk"]),
            })
    return pd.DataFrame(rows)


def _pipeline() -> Pipeline:
    numeric = Pipeline([("imputer", SimpleImputer(strategy="median")),
                        ("scale", StandardScaler())])
    categorical = Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                            ("onehot", OneHotEncoder(handle_unknown="ignore"))])
    prep = ColumnTransformer([("numeric", numeric, NUMERIC_FEATURES),
                              ("categorical", categorical, CATEGORICAL_FEATURES)])
    return Pipeline([("preprocess", prep),
                     ("model", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))])


def train_and_predict(semester: pd.DataFrame, minimum_samples: int = 30) -> dict:
    """Train, evaluate by student-group holdout, then predict each latest record."""
    frame = build_training_frame(semester)
    result = {"status": "insufficient_data", "message": "", "training_rows": len(frame),
              "students": int(frame["student_id"].nunique()) if not frame.empty else 0,
              "class_counts": {}, "metrics": {}, "predictions": pd.DataFrame(),
              "training_frame": frame}
    if len(frame) < minimum_samples or frame[TARGET].nunique() < 2:
        result["message"] = (f"At least {minimum_samples} student-semester transitions and both outcome "
                             "classes are required. Current data does not meet this threshold.")
        return result
    result["class_counts"] = {"Not flagged": int((frame[TARGET] == 0).sum()),
                              "At risk": int((frame[TARGET] == 1).sum())}
    groups = frame["student_id"]
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(frame[FEATURES], frame[TARGET], groups))
    y_train, y_test = frame.iloc[train_idx][TARGET], frame.iloc[test_idx][TARGET]
    if y_train.nunique() < 2 or y_test.nunique() < 2:
        result["message"] = "The student-level holdout did not contain both outcome classes. More historical records are needed."
        return result
    evaluation_model = _pipeline()
    evaluation_model.fit(frame.iloc[train_idx][FEATURES], y_train)
    predicted = evaluation_model.predict(frame.iloc[test_idx][FEATURES])
    probabilities = evaluation_model.predict_proba(frame.iloc[test_idx][FEATURES])[:, 1]
    result["metrics"] = {
        "accuracy": float(accuracy_score(y_test, predicted)),
        "precision": float(precision_score(y_test, predicted, zero_division=0)),
        "recall": float(recall_score(y_test, predicted, zero_division=0)),
        "f1": float(f1_score(y_test, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)) if y_test.nunique() == 2 else None,
        "confusion_matrix": confusion_matrix(y_test, predicted, labels=[0, 1]).tolist(),
        "test_students": int(frame.iloc[test_idx]["student_id"].nunique()),
    }
    # Fit a final model on all historical transitions for current screening.
    final_model = _pipeline()
    final_model.fit(frame[FEATURES], frame[TARGET])
    latest = semester.copy()
    latest["start_date"] = pd.to_datetime(latest["start_date"], errors="coerce")
    latest = latest.sort_values(["student_id", "start_date", "session_id"]).groupby("student_id", as_index=False).tail(1)
    latest["gpa"] = latest["quality_points"] / latest["credit_units"].replace(0, pd.NA)
    latest = latest.dropna(subset=["gpa"])
    current_features = latest.rename(columns={
        "gpa": "previous_gpa", "failed_courses": "previous_failed_courses",
        "passed_courses": "previous_passed_courses", "average_score": "previous_average_score",
        "course_count": "previous_course_count", "credit_units": "previous_credit_units",
        "award_type": "programme_award",
    })[FEATURES]
    if not current_features.empty:
        probs = final_model.predict_proba(current_features)[:, 1]
        predictions = latest[["student_id", "registration_number", "student_name", "department_name",
                             "session_name", "gpa", "failed_courses"]].copy()
        predictions["predicted_risk_probability"] = probs
        predictions["risk_band"] = pd.cut(probs, bins=[-0.001, 0.34, 0.67, 1.001],
                                            labels=["Lower", "Moderate", "Higher"])
        predictions["prediction_note"] = "Experimental estimate for the next observed semester"
        result["predictions"] = predictions.sort_values("predicted_risk_probability", ascending=False)
    result["status"] = "trained"
    result["message"] = "Experimental model trained and evaluated using a student-level holdout."
    return result
