import sqlite3
import unittest
from pathlib import Path

from src.decision_support import collect_evidence, answer_question, build_management_report


class Phase5Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.row_factory = sqlite3.Row
        schema = (Path(__file__).parent / 'src' / 'schema.sql').read_text(encoding='utf-8')
        self.conn.executescript(schema)
        self.conn.execute("INSERT INTO departments(department_id,department_name) VALUES('D1','Computer Science')")
        self.conn.execute("INSERT INTO programmes(programme_id,programme_name,award_type,department_id) VALUES('P1','Computer Science ND','ND','D1')")
        self.conn.execute("INSERT INTO students(student_id,registration_number,first_name,last_name,department_id,programme_id) VALUES('S1','IMT/ND/001','Ada','Okafor','D1','P1')")
        self.conn.execute("INSERT INTO academic_sessions(session_id,session_name,semester,start_date) VALUES('A1','2024/2025','First','2024-09-01')")
        self.conn.execute("INSERT INTO courses(course_id,course_code,course_title,credit_units,department_id) VALUES('C1','CSC101','Introduction to Computing',3,'D1')")
        self.conn.execute("INSERT INTO course_registrations(registration_id,student_id,course_id,session_id) VALUES('CR1','S1','C1','A1')")
        self.conn.execute("INSERT INTO results(result_id,student_id,course_id,session_id,ca_score,exam_score,total_score,result_status) VALUES('R1','S1','C1','A1',20,20,40,'Published')")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def test_missing_result_question_is_database_grounded(self):
        evidence = collect_evidence(self.conn)
        result = answer_question('How many missing results are there?', evidence)
        self.assertIn('0 registered', result['answer'])
        self.assertEqual(len(result['table']), 0)

    def test_management_report_contains_database_counts(self):
        evidence = collect_evidence(self.conn)
        report = build_management_report(evidence)
        self.assertIn('Student records: 1', report)
        self.assertIn('Registered student-course records without a matching result: 0', report)

    def test_unrecognised_question_does_not_guess(self):
        evidence = collect_evidence(self.conn)
        result = answer_question('What is the best colour for the logo?', evidence)
        self.assertEqual(result['title'], 'Question not recognised')


if __name__ == '__main__':
    unittest.main()
