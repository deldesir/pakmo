import unittest
from datetime import date, datetime, timedelta # Keep timedelta if used by new tests

from pakmo import create_app, db
# Comment out or adjust old model imports if they conflict or are no longer used
# from pakmo.models import User, Course, Enrollment, ActivityCompletion, Department, CourseActivity
from pakmo.models import User, Department # Keep User, Department for potential base setup
# Specific models for new tests (like Attendance, Person, NewCourse, etc.) will be imported within test methods or TestNewModels class
from config import TestingConfig
from sqlalchemy.exc import IntegrityError # For testing constraints

# Commenting out the entire TestEnrollmentProperties class as it relies on old models
"""
class TestEnrollmentProperties(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(config_class=TestingConfig)
        # ... (rest of original setUpClass)

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        # ... (rest of original setUp, which uses old models like self.student1 = User(...) with department and role, self.course1 = Course(...), self.act1 = CourseActivity(...))
        # This setup would need to be entirely refactored or removed if these tests are obsolete.
        # For now, the whole class is commented.

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # All original test methods like test_total_activities, test_completed_activities_count_and_progress,
    # test_last_activity_date_and_gap, test_status_property are part of this commented out class.
"""

class TestNewModels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(config_class=TestingConfig)
        # Ensure DB is configured for tests, e.g., in-memory SQLite
        # cls.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        # cls.app.config['TESTING'] = True
        # cls.app.config['WTF_CSRF_ENABLED'] = False


    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        # Minimal setup here, specific tests will create their own data

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_attendance_model(self):
        """Test the Attendance model and its interactions."""
        # Import current models needed for this test
        from pakmo.models import School, AcademicPeriod, Subject, Course as NewCourse, Person, CourseSection, Attendance

        # 1. Setup prerequisite data
        school = School(name="Attendance Test School")
        db.session.add(school)
        db.session.flush()

        academic_period = AcademicPeriod(
            name="Fall 2023 Attend", school_id=school.id,
            start_date=date(2023, 9, 1), end_date=date(2023, 12, 31)
        )
        db.session.add(academic_period)
        db.session.flush()

        subject = Subject(name="Attendance Subject", code="ATTEND001", school_id=school.id)
        db.session.add(subject)
        db.session.flush()

        course = NewCourse(
            name="Attendance Course", school_id=school.id,
            academic_period_id=academic_period.id, subject_id=subject.id
        )
        db.session.add(course)
        db.session.flush()

        student_person = Person(first_name="StudentA", last_name="Attend", email="student.attend@example.com")
        db.session.add(student_person)
        db.session.flush()

        course_section = CourseSection(
            course_id=course.id, school_id=school.id,
            academic_period_id=academic_period.id, section_identifier="S1-ATT"
        )
        db.session.add(course_section)
        db.session.commit()

        # 2. Create an Attendance record
        att_date = date(2023, 10, 1)
        attendance_rec = Attendance(
            course_section_id=course_section.id,
            student_person_id=student_person.id,
            attendance_date=att_date,
            status="present",
            remarks="Checked in"
        )
        db.session.add(attendance_rec)
        db.session.commit()

        # 3. Assert basic properties and relationships
        self.assertIsNotNone(attendance_rec.id)
        self.assertEqual(attendance_rec.status, "present")
        self.assertEqual(attendance_rec.course_section, course_section)
        self.assertEqual(attendance_rec.student_person, student_person)
        self.assertIn(attendance_rec, student_person.attendance_records)
        self.assertIn(attendance_rec, course_section.attendance_records)
        self.assertIsNotNone(repr(attendance_rec))

        # 4. Test unique constraint (course_section_id, student_person_id, attendance_date)
        duplicate_att = Attendance(
            course_section_id=course_section.id, student_person_id=student_person.id,
            attendance_date=att_date, status="late"
        )
        db.session.add(duplicate_att)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # 5. Test check constraint for status
        invalid_status_att = Attendance(
            course_section_id=course_section.id, student_person_id=student_person.id,
            attendance_date=date(2023, 10, 2), status="maybe"
        )
        db.session.add(invalid_status_att)
        with self.assertRaises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        # 6. Test cascade deletion from CourseSection
        attendance_rec_id_for_cascade_test = attendance_rec.id
        db.session.delete(course_section)
        db.session.commit()
        self.assertIsNone(Attendance.query.get(attendance_rec_id_for_cascade_test))

        # 7. Test cascade deletion from Person (student)
        course_section_recreated = CourseSection(
            course_id=course.id, school_id=school.id,
            academic_period_id=academic_period.id, section_identifier="S2-ATT"
        )
        db.session.add(course_section_recreated)
        # student_person was deleted in previous cascade test if not careful, re-fetch or re-create if necessary
        # For this test, assume student_person might have been deleted if CourseSection cascade also deleted Person,
        # or if test order leads to it. Best to ensure student_person is valid here.
        # Let's re-query or create if needed.
        student_person_for_cascade = Person.query.filter_by(email="student.attend@example.com").first()
        if not student_person_for_cascade: # If previous test deleted it via other cascades.
            student_person_for_cascade = Person(first_name="StudentA", last_name="Attend", email="student.attend@example.com")
            db.session.add(student_person_for_cascade)
            db.session.flush()


        attendance_for_person_cascade = Attendance(
            course_section_id=course_section_recreated.id,
            student_person_id=student_person_for_cascade.id,
            attendance_date=att_date,
            status="absent"
        )
        db.session.add(attendance_for_person_cascade)
        db.session.commit()
        attendance_rec_id_for_person_cascade = attendance_for_person_cascade.id

        db.session.delete(student_person_for_cascade)
        db.session.commit()
        self.assertIsNone(Attendance.query.get(attendance_rec_id_for_person_cascade))


if __name__ == '__main__':
    unittest.main()
