import unittest
from datetime import date, datetime, timedelta

from pakmo import create_app, db
from pakmo.models import User, Course, Enrollment, ActivityCompletion, Department, CourseActivity
from pakmo.utils.query_helpers import (
    get_students_with_activity_gap,
    get_students_by_progress,
    get_completed_students
)
from config import TestingConfig

class TestQueryHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(config_class=TestingConfig) # Ensure your app has a 'testing' config
        # Example: app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        # app.config['TESTING'] = True
        # app.config['WTF_CSRF_ENABLED'] = False

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.setup_test_data()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def setup_test_data(self):
        # Departments
        self.dept1 = Department(name="Engineering")
        self.dept2 = Department(name="Humanities")
        db.session.add_all([self.dept1, self.dept2])

        # Users (Students)
        self.student_a = User(first_name="Student", last_name="A", email="a@example.com", department=self.dept1, role="Student", password_hash="a")
        self.student_b = User(first_name="Student", last_name="B", email="b@example.com", department=self.dept1, role="Student", password_hash="b")
        self.student_c = User(first_name="Student", last_name="C", email="c@example.com", department=self.dept2, role="Student", password_hash="c")
        self.student_d = User(first_name="Student", last_name="D", email="d@example.com", department=self.dept2, role="Student", password_hash="d")
        self.student_e = User(first_name="Student", last_name="E", email="e@example.com", department=self.dept1, role="Student", password_hash="e")
        db.session.add_all([self.student_a, self.student_b, self.student_c, self.student_d, self.student_e])

        # Courses
        self.course1 = Course(name="Course 101", category="Intro")
        self.course2 = Course(name="Course 202", category="Advanced")
        db.session.add_all([self.course1, self.course2])

        # Course Activities for Course 1 (e.g., 2 activities)
        self.c1_act1 = CourseActivity(name="C1 Activity 1", order_index=1, course=self.course1)
        self.c1_act2 = CourseActivity(name="C1 Activity 2", order_index=2, course=self.course1)
        db.session.add_all([self.c1_act1, self.c1_act2])

        # Course Activities for Course 2 (e.g., 1 activity)
        self.c2_act1 = CourseActivity(name="C2 Activity 1", order_index=1, course=self.course2)
        db.session.add(self.c2_act1)
        db.session.commit() # Commit users, courses, activities to get IDs

        # Enrollments and Activity Completions
        # Student A: Course 1, 50% progress, last activity 5 days ago. (1/2 activities)
        self.enroll_a_c1 = Enrollment(student=self.student_a, course=self.course1, enrollment_date=date.today() - timedelta(days=10))
        db.session.add(self.enroll_a_c1)
        db.session.commit() # Get ID for enroll_a_c1
        ac_a1 = ActivityCompletion(enrollment_id=self.enroll_a_c1.id, activity_id=self.c1_act1.id, completion_date=datetime.utcnow() - timedelta(days=5))
        db.session.add(ac_a1)

        # Student B: Course 1, 100% progress, last activity 15 days ago. (2/2 activities)
        self.enroll_b_c1 = Enrollment(student=self.student_b, course=self.course1, enrollment_date=date.today() - timedelta(days=20))
        db.session.add(self.enroll_b_c1)
        db.session.commit() # Get ID for enroll_b_c1
        ac_b1 = ActivityCompletion(enrollment_id=self.enroll_b_c1.id, activity_id=self.c1_act1.id, completion_date=datetime.utcnow() - timedelta(days=20))
        ac_b2 = ActivityCompletion(enrollment_id=self.enroll_b_c1.id, activity_id=self.c1_act2.id, completion_date=datetime.utcnow() - timedelta(days=15))
        db.session.add_all([ac_b1, ac_b2])

        # Student C: Course 1, 0% progress (explicitly no completions), last activity 35 days ago (via enrollment).
        # For activity_gap to be 35, we need a completion. So, 50% progress, last activity 35 days ago.
        self.enroll_c_c1 = Enrollment(student=self.student_c, course=self.course1, enrollment_date=date.today() - timedelta(days=40))
        db.session.add(self.enroll_c_c1)
        db.session.commit() # Get ID for enroll_c_c1
        ac_c1 = ActivityCompletion(enrollment_id=self.enroll_c_c1.id, activity_id=self.c1_act1.id, completion_date=datetime.utcnow() - timedelta(days=35))
        db.session.add(ac_c1) # Student C is 50% in C1, last activity 35 days ago

        # Student D: Course 2, 100% progress (1/1 activity), last activity 2 days ago.
        self.enroll_d_c2 = Enrollment(student=self.student_d, course=self.course2, enrollment_date=date.today() - timedelta(days=5))
        db.session.add(self.enroll_d_c2)
        db.session.commit() # Get ID for enroll_d_c2
        ac_d1 = ActivityCompletion(enrollment_id=self.enroll_d_c2.id, activity_id=self.c2_act1.id, completion_date=datetime.utcnow() - timedelta(days=2))
        db.session.add(ac_d1)

        # Student E: Course 1, 0% progress, enrolled 3 days ago ("Just Started" status).
        self.enroll_e_c1 = Enrollment(student=self.student_e, course=self.course1, enrollment_date=date.today() - timedelta(days=3))
        db.session.add(self.enroll_e_c1)

        db.session.commit()


    def test_get_students_with_activity_gap(self):
        # Student C in Course 1 has activity gap of 35 days
        students = get_students_with_activity_gap(min_days=30)
        self.assertIn(self.student_c, students)
        self.assertEqual(len(students), 1)

        students_c1 = get_students_with_activity_gap(min_days=30, course_id=self.course1.id)
        self.assertIn(self.student_c, students_c1)
        self.assertEqual(len(students_c1), 1)

        students_c2 = get_students_with_activity_gap(min_days=30, course_id=self.course2.id)
        self.assertEqual(len(students_c2), 0)

        students_low_gap = get_students_with_activity_gap(min_days=1)
        # A (5), B (15), C (35), D (2)
        self.assertIn(self.student_a, students_low_gap)
        self.assertIn(self.student_b, students_low_gap)
        self.assertIn(self.student_c, students_low_gap)
        self.assertIn(self.student_d, students_low_gap)
        self.assertEqual(len(students_low_gap), 4) # E has no completions, so gap is None


    def test_get_students_by_progress(self):
        # Course 1: A (50%), B (100%), C (50%), E (0%)
        # Course 2: D (100%)

        # Students with 0-50% progress in any course
        students_0_50_any = get_students_by_progress(min_percentage=0, max_percentage=50)
        self.assertIn(self.student_a, students_0_50_any) # C1 50%
        self.assertIn(self.student_c, students_0_50_any) # C1 50%
        self.assertIn(self.student_e, students_0_50_any) # C1 0%
        self.assertEqual(len(students_0_50_any), 3)

        # Students with 0-50% progress in Course 1
        students_0_50_c1 = get_students_by_progress(min_percentage=0, max_percentage=50, course_id=self.course1.id)
        self.assertIn(self.student_a, students_0_50_c1)
        self.assertIn(self.student_c, students_0_50_c1)
        self.assertIn(self.student_e, students_0_50_c1)
        self.assertEqual(len(students_0_50_c1), 3)

        # Students with 100% progress in Course 1
        students_100_c1 = get_students_by_progress(min_percentage=100, max_percentage=100, course_id=self.course1.id)
        self.assertIn(self.student_b, students_100_c1)
        self.assertEqual(len(students_100_c1), 1)

        # Students with exactly 50% progress in Course 1
        students_50_c1 = get_students_by_progress(min_percentage=50, max_percentage=50, course_id=self.course1.id)
        self.assertIn(self.student_a, students_50_c1)
        self.assertIn(self.student_c, students_50_c1)
        self.assertEqual(len(students_50_c1), 2)


    def test_get_completed_students(self):
        # Student B completed Course 1
        completed_c1 = get_completed_students(course_id=self.course1.id)
        self.assertIn(self.student_b, completed_c1)
        self.assertEqual(len(completed_c1), 1)

        # Student D completed Course 2
        completed_c2 = get_completed_students(course_id=self.course2.id)
        self.assertIn(self.student_d, completed_c2)
        self.assertEqual(len(completed_c2), 1)

        # No one completed a non-existent course ID
        completed_c3 = get_completed_students(course_id=999)
        self.assertEqual(len(completed_c3), 0)

if __name__ == '__main__':
    unittest.main()
