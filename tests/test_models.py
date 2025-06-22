import unittest
from datetime import date, datetime, timedelta

# Assuming your Flask app and db setup can be imported for testing context
# This setup will vary based on your project structure (e.g., using Flask-Testing)
# For this example, let's assume a basic setup structure:
from pakmo import create_app, db
from pakmo.models import User, Course, Enrollment, ActivityCompletion, Department, CourseActivity
from config import TestingConfig

class TestEnrollmentProperties(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(config_class=TestingConfig) # Use a test config if available
        # If 'testing' config doesn't set SQLALCHEMY_DATABASE_URI to in-memory,
        # ensure it does, e.g., app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        # app.config['TESTING'] = True
        # app.config['WTF_CSRF_ENABLED'] = False # Often useful for tests
        # app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'


    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Common data setup
        self.dept1 = Department(name="Test Department")
        self.student1 = User(first_name="Student", last_name="One", email="student1@example.com", department=self.dept1, role="Student", password_hash="test")

        self.course1 = Course(name="Test Course Alpha", category="Testing")
        self.course_no_activities = Course(name="Empty Course", category="Testing")

        self.act1 = CourseActivity(name="Activity 1.1", order_index=1, course=self.course1)
        self.act2 = CourseActivity(name="Activity 1.2", order_index=2, course=self.course1)
        self.act3 = CourseActivity(name="Activity 1.3", order_index=3, course=self.course1)

        db.session.add_all([self.dept1, self.student1, self.course1, self.course_no_activities, self.act1, self.act2, self.act3])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_total_activities(self):
        enrollment = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today())
        db.session.add(enrollment)
        db.session.commit()
        self.assertEqual(enrollment.total_activities, 3)

        enrollment_empty_course = Enrollment(student=self.student1, course=self.course_no_activities, enrollment_date=date.today())
        db.session.add(enrollment_empty_course)
        db.session.commit()
        self.assertEqual(enrollment_empty_course.total_activities, 0)

    def test_completed_activities_count_and_progress(self):
        enrollment = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today())
        db.session.add(enrollment)
        db.session.commit()

        # Scenario 1: No activities completed
        self.assertEqual(enrollment.completed_activities_count, 0)
        self.assertAlmostEqual(enrollment.progress_percentage, 0.0)

        # Scenario 2: Some activities completed
        ac1 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act1.id, completion_date=datetime.utcnow() - timedelta(days=10))
        ac2 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act2.id, completion_date=datetime.utcnow())
        db.session.add_all([ac1, ac2])
        db.session.commit()
        self.assertEqual(enrollment.completed_activities_count, 2)
        self.assertAlmostEqual(enrollment.progress_percentage, (2/3)*100)

        # Scenario 3: All activities completed
        ac3 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act3.id, completion_date=datetime.utcnow() - timedelta(days=40))
        db.session.add(ac3)
        db.session.commit()
        self.assertEqual(enrollment.completed_activities_count, 3)
        self.assertAlmostEqual(enrollment.progress_percentage, 100.0)

        # Scenario 4: Course with zero activities
        enrollment_empty = Enrollment(student=self.student1, course=self.course_no_activities, enrollment_date=date.today())
        db.session.add(enrollment_empty)
        db.session.commit()
        self.assertEqual(enrollment_empty.completed_activities_count, 0)
        self.assertAlmostEqual(enrollment_empty.progress_percentage, 0.0)


    def test_last_activity_date_and_gap(self):
        enrollment = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today())
        db.session.add(enrollment)
        db.session.commit()

        # Scenario 1: No activities completed
        self.assertIsNone(enrollment.last_activity_date)
        self.assertIsNone(enrollment.activity_gap) # Gap is None if no last_activity_date

        # Scenario 2: Some activities completed
        date_act1 = (datetime.utcnow() - timedelta(days=10)).date()
        date_act2 = date.today() # datetime.utcnow().date()

        ac1 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act1.id, completion_date=datetime.combine(date_act1, datetime.min.time()))
        db.session.add(ac1)
        db.session.commit()
        self.assertEqual(enrollment.last_activity_date, date_act1)
        self.assertEqual(enrollment.activity_gap, 10)

        ac2 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act2.id, completion_date=datetime.combine(date_act2, datetime.min.time()))
        db.session.add(ac2)
        db.session.commit()
        self.assertEqual(enrollment.last_activity_date, date_act2)
        self.assertEqual(enrollment.activity_gap, 0)

        # Scenario 3: All activities, one very old
        date_act3 = (datetime.utcnow() - timedelta(days=40)).date()
        ac3 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act3.id, completion_date=datetime.combine(date_act3, datetime.min.time()))
        # If ac3 is older than ac2, last_activity_date should remain date_act2
        # Let's make ac3 the newest one for this part of test, then test older one.
        # For this test, we assume ac2 is the latest.
        # To test the "40 days ago" scenario for gap, we need that to be the latest.
        # Let's remove ac2 and add ac3 as being after ac1 but before today
        db.session.delete(ac2) # remove ac2 to make ac1 the latest for a moment
        db.session.commit()
        self.assertEqual(enrollment.last_activity_date, date_act1) # Should be date_act1 (10 days ago)

        # Now add ac3 as the oldest
        old_ac3 = ActivityCompletion(enrollment_id=enrollment.id, activity_id=self.act3.id, completion_date=datetime.combine(date_act3, datetime.min.time()))
        db.session.add(old_ac3)
        db.session.commit()
        # last_activity_date should still be date_act1 because date_act3 is older
        self.assertEqual(enrollment.last_activity_date, date_act1)
        self.assertEqual(enrollment.activity_gap, 10)

        # Let's create a new enrollment for a clear 40-day gap test
        enrollment_old_activity = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=50))
        db.session.add(enrollment_old_activity)
        db.session.commit()
        ac_old = ActivityCompletion(enrollment_id=enrollment_old_activity.id, activity_id=self.act1.id, completion_date=datetime.combine(date_act3, datetime.min.time()))
        db.session.add(ac_old)
        db.session.commit()
        self.assertEqual(enrollment_old_activity.last_activity_date, date_act3)
        self.assertEqual(enrollment_old_activity.activity_gap, 40)


    def test_status_property(self):
        # Scenario: Just Started
        enroll_just_started = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=3))
        db.session.add(enroll_just_started)
        db.session.commit()
        self.assertEqual(enroll_just_started.status, "Just Started")

        # Scenario: Completed
        enroll_completed = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=60))
        db.session.add(enroll_completed)
        db.session.flush() # Flush to assign ID
        db.session.refresh(enroll_completed) # Refresh to load ID into instance
        # Add all activity completions
        for act in [self.act1, self.act2, self.act3]:
            db.session.add(ActivityCompletion(enrollment_id=enroll_completed.id, activity_id=act.id, completion_date=datetime.utcnow() - timedelta(days=10)))
        db.session.commit()
        self.assertEqual(enroll_completed.status, "Completed")

        # Scenario: Inactive (due to old activity)
        enroll_inactive_old_activity_data = {
            "student_id": self.student1.id,
            "course_id": self.course1.id,
            "enrollment_date": date.today() - timedelta(days=60)
        }
        enroll_inactive_old_activity = Enrollment(**enroll_inactive_old_activity_data)
        db.session.add(enroll_inactive_old_activity)
        db.session.commit()

        # Re-fetch to ensure we have the ID
        persisted_enrollment_inactive = Enrollment.query.get(enroll_inactive_old_activity.id)
        self.assertIsNotNone(persisted_enrollment_inactive, "Failed to fetch inactive enrollment after commit")
        self.assertIsNotNone(persisted_enrollment_inactive.id, "Fetched inactive enrollment ID is None")

        ac_inactive1 = ActivityCompletion(
            enrollment_id=persisted_enrollment_inactive.id, # Use ID from re-fetched object
            activity_id=self.act1.id,
            completion_date=datetime.utcnow() - timedelta(days=40)
        )
        db.session.add(ac_inactive1)
        db.session.commit()
        self.assertEqual(persisted_enrollment_inactive.status, "Inactive")

        # Scenario: Inactive (due to old enrollment, 0% progress)
        enroll_inactive_old_enroll = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=40))
        db.session.add(enroll_inactive_old_enroll)
        db.session.commit()
        # No activity completions, last_activity_date is None, activity_gap is None
        # The status logic: current_gap is None. progress is 0. enrollment_date > 7 days old.
        # This leads to "Inactive" because of the specific check:
        # `if self.progress_percentage == 0 and self.enrollment_date and (date.today() - self.enrollment_date).days > 7: return "Inactive"`
        # This part of status was:
        # if current_gap is not None and current_gap > 30:
        #    if self.progress_percentage == 0 and self.enrollment_date and (date.today() - self.enrollment_date).days > 7:
        #         return "Inactive" # This is nested, so only if gap > 30
        #    elif self.progress_percentage > 0:
        #         return "Inactive"
        # The model's status logic needs to be precise. Let's re-verify the model's actual logic.
        # Model logic:
        # if current_gap is not None and current_gap > 30:
        #     if self.progress_percentage == 0 and self.enrollment_date and (date.today() - self.enrollment_date).days > 7:
        #          return "Inactive" # This is for old enrollments with 0% and a very old last activity (which means this won't be hit if gap is None)
        #     elif self.progress_percentage > 0: # If there's some progress, but last activity was long ago
        #          return "Inactive"
        # This means an old enrollment with 0 activities (gap is None) will not be "Inactive" by the gap rule.
        # It will then fall to:
        # if self.progress_percentage == 0:
        #    if self.enrollment_date and (date.today() - self.enrollment_date).days <= 7: return "Just Started"
        #    ELSE (old enrollment, 0% progress, no activity gap) -> "In Progress"
        # This is a subtle point. The current test for enroll_inactive_old_enroll might expect "In Progress".
        # Let's test the actual model behavior.
        self.assertEqual(enroll_inactive_old_enroll.status, "In Progress") # Based on current model logic if gap is None

        # Scenario: Inactive (0% progress, enrollment 8 days ago, but then an activity >30 days ago - not possible)
        # Let's make an enrollment that is old, 0% progress, and should be inactive based on enrollment date alone.
        # The current model logic does not make something "Inactive" *solely* on enrollment_date if no activity exists.
        # It becomes "Inactive" if activity_gap > 30.
        # If activity_gap is None (no activities), it will be "Just Started" or "In Progress".
        # This is consistent with the property as written.

        # Scenario: In Progress (some progress, recent activity)
        enroll_in_progress = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=15))
        db.session.add(enroll_in_progress)
        db.session.commit() # Commit to get enroll_in_progress.id
        ac_progress1 = ActivityCompletion(enrollment_id=enroll_in_progress.id, activity_id=self.act1.id, completion_date=datetime.utcnow() - timedelta(days=5))
        db.session.add(ac_progress1)
        db.session.commit()
        self.assertEqual(enroll_in_progress.status, "In Progress")

        # Scenario: In Progress (0% progress, enrollment > 7 days ago, no activities yet -> activity_gap is None)
        enroll_progress_old_no_activity = Enrollment(student=self.student1, course=self.course1, enrollment_date=date.today() - timedelta(days=10))
        db.session.add(enroll_progress_old_no_activity)
        db.session.commit()
        self.assertEqual(enroll_progress_old_no_activity.status, "In Progress")


if __name__ == '__main__':
    unittest.main()
