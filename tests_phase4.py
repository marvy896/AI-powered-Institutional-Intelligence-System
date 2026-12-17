import unittest
import pandas as pd
from src.predictive import build_training_frame, train_and_predict

class Phase4Tests(unittest.TestCase):
    def sample(self):
        rows=[]
        for student in range(40):
            for term in range(3):
                risky = int((student % 4 == 0 and term > 0) or (student % 7 == 0 and term == 2))
                gpa = 1.5 if risky else 3.0
                rows.append({
                    'student_id':f'S{student}', 'registration_number':f'R{student}',
                    'student_name':f'Student {student}', 'department_name':'Test Department',
                    'programme_award':'ND', 'session_id':f'A{term}',
                    'session_name':f'Session {term}', 'start_date':f'202{term}-01-01',
                    'course_count':5, 'credit_units':15, 'quality_points':gpa*15,
                    'failed_courses':2 if risky else 0, 'passed_courses':3 if risky else 5,
                    'average_score':35 if risky else 70,
                })
        return pd.DataFrame(rows)

    def test_training_frame_uses_prior_semester(self):
        frame=build_training_frame(self.sample())
        self.assertEqual(len(frame),80)
        self.assertTrue((frame['previous_session'] != frame['next_session']).all())
        self.assertEqual(frame['student_id'].nunique(),40)

    def test_model_trains_and_predicts(self):
        result=train_and_predict(self.sample())
        self.assertEqual(result['status'],'trained')
        self.assertEqual(len(result['predictions']),40)
        self.assertIn('recall',result['metrics'])

if __name__=='__main__':
    unittest.main()
