import unittest
import json
from datetime import date, datetime, timedelta

from pakmo import create_app, db
from pakmo.models import User, Course, Enrollment, ActivityCompletion, Department, CourseActivity
# No query helpers needed here directly, we test their effect via API

from config import TestingConfig

class BaseAPITestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(config_class=TestingConfig)
        # These are now set in TestingConfig, but can be overridden here if needed
        # cls.app.config['TESTING'] = True
        # cls.app.config['WTF_CSRF_ENABLED'] = False
        # Ensure SERVER_NAME is set if url_for is used without request context in app code being tested
        # cls.app.config['SERVER_NAME'] = 'localhost.localdomain' # Or appropriate
        # For testing login_required, we need session handling to work.
        # SECRET_KEY is vital. 'testing' config should set one.

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()
        self._login_credentials = {} # To store credentials for login helper
        self.setup_test_data()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _login(self, email, password="password"):
        # Note: This is a basic login helper. Real login involves posting to /auth/login.
        # For API tests, if using session auth, you might need to simulate the session.
        # A simpler way for tests can be to use Flask-Login's test utilities if available,
        # or to temporarily disable login_required in a testing config / test setup.
        # For now, let's assume we can "log in" a user for test client session.
        # This often involves using the test client to post to the login route.

        # Create user if not exists for login helper, or use pre-made test users
        user = User.query.filter_by(email=email).first()
        if not user:
             # This is just for helper, actual test users should be in setup_test_data
            print(f"Test login helper: User {email} not found in test data for login.")
            return None

        # Simulate login by setting current_user in test context if possible,
        # or by using the client to perform a real login.
        # Flask-Login's `login_user` requires a request context.
        # The most robust way is to make the client POST to the login view.

        # Store credentials for direct use if login_user can be called in tests
        self._login_credentials[email] = password

        # Actual login via POST request
        response = self.client.post('/auth/login', data=dict(
            email=email,
            password=password
        ), follow_redirects=True)
        return response


    def _logout(self):
        return self.client.get('/auth/logout', follow_redirects=True)


    def setup_test_data(self):
        # Departments
        self.dept_eng = Department(name="Engineering")
        self.dept_hum = Department(name="Humanities")
        db.session.add_all([self.dept_eng, self.dept_hum])

        # Users
        from werkzeug.security import generate_password_hash
        test_password_hash = generate_password_hash("password")

        self.admin_user = User(
            first_name="Admin", last_name="User", email="admin@example.com",
            department=self.dept_eng, role="Admin", password_hash=test_password_hash
        )
        self.student1 = User(
            first_name="Student", last_name="One", email="s1@example.com",
            department=self.dept_eng, role="Student", password_hash=test_password_hash
        )
        self.student2 = User(
            first_name="Student", last_name="Two", email="s2@example.com",
            department=self.dept_hum, role="Student", password_hash=test_password_hash
        )
        self.student3 = User(
            first_name="Student", last_name="Three", email="s3@example.com",
            department=self.dept_eng, role="Student", password_hash=test_password_hash
        ) # No enrollments initially

        db.session.add_all([self.admin_user, self.student1, self.student2, self.student3])
        db.session.commit()


        # Courses
        self.course_py = Course(name="Python Programming", category="Programming")
        self.course_ml = Course(name="Machine Learning", category="AI")
        self.course_hist = Course(name="World History", category="Humanities") # No activities
        db.session.add_all([self.course_py, self.course_ml, self.course_hist])
        db.session.commit()

        # Activities for Python Course
        self.py_act1 = CourseActivity(name="PY Intro", order_index=1, course=self.course_py)
        self.py_act2 = CourseActivity(name="PY Loops", order_index=2, course=self.course_py)
        self.py_act3 = CourseActivity(name="PY Functions", order_index=3, course=self.course_py)
        db.session.add_all([self.py_act1, self.py_act2, self.py_act3])

        # Activities for ML Course
        self.ml_act1 = CourseActivity(name="ML Basics", order_index=1, course=self.course_ml)
        self.ml_act2 = CourseActivity(name="ML Advanced", order_index=2, course=self.course_ml)
        db.session.add_all([self.ml_act1, self.ml_act2])
        db.session.commit()

        # Enrollments & Completions
        # Student1: Python (100% done, last activity 5 days ago), ML (50% done, last activity 35 days ago)
        self.enroll_s1_py = Enrollment(student=self.student1, course=self.course_py, enrollment_date=date.today() - timedelta(days=20))
        self.enroll_s1_ml = Enrollment(student=self.student1, course=self.course_ml, enrollment_date=date.today() - timedelta(days=40))
        db.session.add_all([self.enroll_s1_py, self.enroll_s1_ml])
        db.session.commit()

        # S1 Python Completions (all 3)
        db.session.add(ActivityCompletion(enrollment=self.enroll_s1_py, activity=self.py_act1, completion_date=datetime.utcnow() - timedelta(days=10)))
        db.session.add(ActivityCompletion(enrollment=self.enroll_s1_py, activity=self.py_act2, completion_date=datetime.utcnow() - timedelta(days=7)))
        db.session.add(ActivityCompletion(enrollment=self.enroll_s1_py, activity=self.py_act3, completion_date=datetime.utcnow() - timedelta(days=5)))

        # S1 ML Completions (1 of 2)
        db.session.add(ActivityCompletion(enrollment=self.enroll_s1_ml, activity=self.ml_act1, completion_date=datetime.utcnow() - timedelta(days=35)))

        # Student2: Python (0% done, enrolled 3 days ago - "Just Started")
        self.enroll_s2_py = Enrollment(student=self.student2, course=self.course_py, enrollment_date=date.today() - timedelta(days=3))
        db.session.add(self.enroll_s2_py)

        # Student2: ML (100% done, last activity 1 day ago)
        self.enroll_s2_ml = Enrollment(student=self.student2, course=self.course_ml, enrollment_date=date.today() - timedelta(days=10))
        db.session.add(self.enroll_s2_ml)
        db.session.commit()
        db.session.add(ActivityCompletion(enrollment=self.enroll_s2_ml, activity=self.ml_act1, completion_date=datetime.utcnow() - timedelta(days=2)))
        db.session.add(ActivityCompletion(enrollment=self.enroll_s2_ml, activity=self.ml_act2, completion_date=datetime.utcnow() - timedelta(days=1)))

        db.session.commit()


class TestAPIEndpoints(BaseAPITestCase):

    def test_ping_unauthenticated(self):
        response = self.client.get('/api/v1/ping')
        self.assertEqual(response.status_code, 401)
        data = json.loads(response.data)
        self.assertEqual(data.get('error'), 'Unauthorized')
        # self._logout() # No longer needed to be commented out if template error is fixed.
        # However, logout is not typically part of an unauthenticated test.
        # Let's keep it commented to ensure the test focuses on the unauthenticated ping.

    def test_ping_authenticated(self):
        self._login(self.admin_user.email) # Log in as admin
        response = self.client.get('/api/v1/ping')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data.get('message'), 'pong from API v1')
        self.assertEqual(data.get('status'), 'success')
        self._logout()

    # Course Endpoints
    def test_list_courses(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/courses')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertTrue(any(c['name'] == 'Python Programming' for c in data))
        # Check structure of one item
        if data:
            self.assertIn('id', data[0])
            self.assertIn('name', data[0])
            self.assertIn('category', data[0])
            self.assertIn('total_enrollments', data[0])
        self._logout()

    def test_get_course_detail_valid(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/courses/{self.course_py.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], self.course_py.id)
        self.assertEqual(data['name'], 'Python Programming')
        self.assertIn('students_completed_count', data)
        self.assertIn('average_progress_active_enrollments', data)
        # S1 completed, S2 is 0% ("Just Started", so active)
        self.assertEqual(data['students_completed_count'], 1)
        self.assertEqual(data['active_enrollments_count'], 1) # S2 is active, S1 is not (completed)
        self.assertAlmostEqual(data['average_progress_active_enrollments'], 0.0) # S2 has 0%
        self._logout()

    def test_get_course_detail_invalid(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/courses/9999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data.get('error'), 'Not Found')
        self._logout()

    def test_get_course_activity_summary(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/courses/{self.course_py.id}/activity_summary')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 3) # py_act1, py_act2, py_act3
        # Student1 completed all 3, Student2 completed 0 for Python course
        for activity_summary in data:
            self.assertIn('id', activity_summary)
            self.assertIn('name', activity_summary)
            self.assertIn('order_index', activity_summary)
            self.assertIn('completed_by_count', activity_summary)
            if activity_summary['id'] in [self.py_act1.id, self.py_act2.id, self.py_act3.id]:
                 self.assertEqual(activity_summary['completed_by_count'], 1) # Only Student1
        self._logout()

    # Student Endpoints
    def test_list_students_no_filters(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/students')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        # We have 3 students: s1, s2, s3. Admin is not 'Student' role.
        self.assertEqual(len(data), 3)
        student_full_names = [s['full_name'] for s in data]
        self.assertIn('Student One', student_full_names)
        self.assertIn('Student Two', student_full_names)
        self.assertIn('Student Three', student_full_names)
        # Check structure of one item for new name fields
        if data:
            self.assertIn('first_name', data[0])
            self.assertIn('last_name', data[0])
            self.assertIn('full_name', data[0])
            self.assertEqual(data[0]['first_name'], 'Student') # Assuming order by name, s1 or s2 or s3
        self._logout()

    def test_list_students_with_course_filter(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students?course_id={self.course_py.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        # S1 and S2 are enrolled in Python course
        # S3 is not enrolled in anything here.
        # The filter logic for list_students with only course_id returns students enrolled in that course.
        self.assertEqual(len(data), 2)
        student_full_names = [s['full_name'] for s in data]
        self.assertIn('Student One', student_full_names)
        self.assertIn('Student Two', student_full_names)
        for s_data in data:
            self.assertIsNotNone(s_data['enrollment_specific_to_course_filter'])
            self.assertNotEqual(s_data['enrollment_specific_to_course_filter'], "N/A")
            self.assertEqual(s_data['enrollment_specific_to_course_filter']['course_id'], self.course_py.id)
        self._logout()

    def test_list_students_with_activity_gap_filter(self):
        self._login(self.admin_user.email)
        # S1 in ML has gap of 35 days
        response = self.client.get(f'/api/v1/students?min_activity_gap=30&course_id={self.course_ml.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_list_students_with_progress_filter(self):
        self._login(self.admin_user.email)
        # S1 in Python is 100%, S2 in Python is 0%
        response = self.client.get(f'/api/v1/students?min_progress=90&max_progress=100&course_id={self.course_py.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_get_student_detail_valid(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students/{self.student1.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], self.student1.id)
        self.assertEqual(data['first_name'], 'Student')
        self.assertEqual(data['last_name'], 'One')
        self.assertEqual(data['full_name'], 'Student One')
        self.assertIsInstance(data['enrollments'], list)
        self.assertEqual(len(data['enrollments']), 2) # Enrolled in Python and ML
        py_enroll = next(e for e in data['enrollments'] if e['course_name'] == 'Python Programming')
        self.assertAlmostEqual(py_enroll['progress_percentage'], 100.0)
        self.assertEqual(py_enroll['status'], "Completed")
        self._logout()

    def test_get_student_detail_invalid(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/students/9999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data.get('error'), 'Not Found') # Or specific message from first_or_404
        self.assertEqual(data.get('message'), 'Student not found or user is not a student.')
        self._logout()

    # Department Endpoints
    def test_list_departments(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/departments')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIsInstance(data, list)
        self.assertTrue(any(d['name'] == 'Engineering' for d in data))
        eng_dept_data = next(d for d in data if d['name'] == 'Engineering')
        self.assertEqual(eng_dept_data['total_users_count'], 3) # admin, s1, s3
        self._logout()

    def test_get_department_detail_valid(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/departments/{self.dept_eng.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['id'], self.dept_eng.id)
        self.assertEqual(data['name'], 'Engineering')
        self.assertIsInstance(data['users_in_department'], list)
        self.assertEqual(len(data['users_in_department']), 3) # admin, s1, s3
        self.assertIn('department_course_statistics', data)
        stats = data['department_course_statistics']
        # S1 (Eng): Python (100%), ML (50%)
        # S3 (Eng): No enrollments
        # Admin (Eng): No enrollments as student
        self.assertEqual(stats['total_student_enrollments'], 2) # S1 in Py, S1 in ML
        self.assertEqual(stats['total_completed_enrollments_by_students'], 1) # S1 completed Python
        self.assertEqual(len(stats['courses_engaged_with']), 2) # Python and ML
        py_engagement = next(c for c in stats['courses_engaged_with'] if c['course_name'] == 'Python Programming')
        self.assertEqual(py_engagement['num_students_enrolled'], 1) # S1
        self.assertEqual(py_engagement['num_students_completed'], 1) # S1
        self._logout()

    def test_get_department_detail_invalid(self):
        self._login(self.admin_user.email)
        response = self.client.get('/api/v1/departments/9999')
        self.assertEqual(response.status_code, 404)
        data = json.loads(response.data)
        self.assertEqual(data.get('error'), 'Not Found')
        self._logout()

    # Tests for /api/v1/students with new filters and sorting
    def test_list_students_filter_by_course(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students?course_id={self.course_py.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 2) # S1 and S2 are in Python
        student_names = {s['full_name'] for s in data}
        self.assertIn('Student One', student_names)
        self.assertIn('Student Two', student_names)
        self._logout()

    def test_list_students_filter_by_department(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students?department_id={self.dept_eng.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        # S1 and S3 are in Engineering. Admin is also in Eng but not 'Student' role.
        self.assertEqual(len(data), 2)
        student_names = {s['full_name'] for s in data}
        self.assertIn('Student One', student_names)
        self.assertIn('Student Three', student_names) # S3 has no enrollments but is in dept.
        self._logout()

    def test_list_students_filter_by_status_completed(self):
        self._login(self.admin_user.email)
        # S1 completed Python, S2 completed ML
        response = self.client.get(f'/api/v1/students?status=Completed&course_id={self.course_py.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')

        response_ml = self.client.get(f'/api/v1/students?status=Completed&course_id={self.course_ml.id}')
        data_ml = json.loads(response_ml.data)
        self.assertEqual(response_ml.status_code, 200)
        self.assertEqual(len(data_ml), 1)
        self.assertEqual(data_ml[0]['full_name'], 'Student Two')
        self._logout()

    def test_list_students_filter_by_status_in_progress(self):
        self._login(self.admin_user.email)
        # S1 is In Progress for ML (50%)
        response = self.client.get(f'/api/v1/students?status=In Progress&course_id={self.course_ml.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_list_students_filter_by_status_not_started(self):
        self._login(self.admin_user.email)
        # S2 is Not Started (actually "Just Started" which is 0%) for Python
        # The status property might map 0% to "Not Started" or "In Progress".
        # Let's assume "Not Started" is the status for 0% and no activity.
        # Student 2, Python course: 0% progress, enrolled 3 days ago.
        # This test depends on the exact logic of Enrollment.status property.
        # If "Just Started" is a distinct status, test for that.
        # Current Enrollment.status for 0% is "Just Started".
        response = self.client.get(f'/api/v1/students?status=Just Started&course_id={self.course_py.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student Two')
        self._logout()

    def test_list_students_filter_by_progress_range(self):
        self._login(self.admin_user.email)
        # S1 in ML is 50%
        response = self.client.get(f'/api/v1/students?progress_min=40&progress_max=60&course_id={self.course_ml.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_list_students_filter_by_min_activity_gap(self):
        self._login(self.admin_user.email)
        # S1 in ML has activity gap of 35 days
        response = self.client.get(f'/api/v1/students?min_activity_gap=30&course_id={self.course_ml.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_list_students_combined_filters(self):
        self._login(self.admin_user.email)
        # S1 in ML: dept_eng, course_ml, status In Progress, progress 50%, gap 35 days
        response = self.client.get(
            f'/api/v1/students?department_id={self.dept_eng.id}&course_id={self.course_ml.id}&status=In Progress&progress_min=40&progress_max=60&min_activity_gap=30'
        )
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['full_name'], 'Student One')
        self._logout()

    def test_list_students_sort_by_first_name_asc(self):
        self._login(self.admin_user.email)
        # All students have first_name "Student". Last names: One, Two, Three
        # Sorting by first_name won't change order much, rely on secondary sort (last_name by default in model or tie-break by id)
        # The API implementation sorts by last_name if first_names are equal.
        response = self.client.get(f'/api/v1/students?sort_by=first_name&sort_order=asc')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 3)
        # Default sort in model is (first_name, last_name). API is now explicit.
        # Expected: One, Three, Two (alphabetical by last name)
        self.assertEqual(data[0]['last_name'], 'One')
        self.assertEqual(data[1]['last_name'], 'Three')
        self.assertEqual(data[2]['last_name'], 'Two')
        self._logout()

    def test_list_students_sort_by_last_name_desc(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students?sort_by=last_name&sort_order=desc')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 3)
        # Expected: Two, Three, One
        self.assertEqual(data[0]['last_name'], 'Two')
        self.assertEqual(data[1]['last_name'], 'Three')
        self.assertEqual(data[2]['last_name'], 'One')
        self._logout()

    def test_list_students_sort_by_progress_on_course_asc(self):
        self._login(self.admin_user.email)
        # On Python course: S2 is 0%, S1 is 100%
        response = self.client.get(f'/api/v1/students?course_id={self.course_py.id}&sort_by=progress_percentage&sort_order=asc')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['full_name'], 'Student Two') # 0%
        self.assertEqual(data[1]['full_name'], 'Student One') # 100%
        self.assertTrue(data[0]['relevant_enrollment']['progress_percentage'] <= data[1]['relevant_enrollment']['progress_percentage'])
        self._logout()

    def test_list_students_sort_by_activity_gap_on_course_desc(self):
        self._login(self.admin_user.email)
        # On ML course: S1 gap 35 days, S2 gap is small (completed recently)
        # S2 last_activity_date is 1 day ago, so gap is 1 day.
        response = self.client.get(f'/api/v1/students?course_id={self.course_ml.id}&sort_by=activity_gap&sort_order=desc')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]['full_name'], 'Student One') # 35 days gap
        self.assertEqual(data[1]['full_name'], 'Student Two') # smaller gap
        self.assertTrue(data[0]['relevant_enrollment']['activity_gap'] >= data[1]['relevant_enrollment']['activity_gap'])
        self._logout()

    def test_list_students_empty_result_with_filters(self):
        self._login(self.admin_user.email)
        response = self.client.get(f'/api/v1/students?course_id={self.course_hist.id}') # No one enrolled in History
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(data), 0)
        self._logout()


if __name__ == '__main__':
    unittest.main()
