
from src.decision_support import classify_question_intent

test_questions = {
    "Which department is doing best?": "department_performance",
    "Where are pass rates lowest across departments?": "department_performance",
    "Which courses have the highest failure rates?": "course_performance",
    "How many students need academic support?": "academic_risk",
    "How many results are yet to be uploaded?": "result_completeness",
    "How many results have been published?": "result_status",
    "What percentage of registered courses have results?": "result_coverage",
    "Give me the institution's current position.": "institutional_overview",
    "How many students are enrolled?": "institutional_overview",
    "Tell me a joke.": "unknown",
}

print("\nAI-IIS INTENT CLASSIFICATION TEST")
print("-" * 55)

passed = 0

for question, expected in test_questions.items():
    actual = classify_question_intent(question)

    result = "PASS" if actual == expected else "FAIL"

    print(f"{result}: {question}")
    print(f"  Expected: {expected} | Actual: {actual}")

    if actual == expected:
        passed += 1

print("-" * 55)
print(f"RESULT: {passed}/{len(test_questions)} tests passed.")

assert passed == len(test_questions), "Some intent tests failed."

print("ALL INTENT CLASSIFICATION TESTS PASSED!")
