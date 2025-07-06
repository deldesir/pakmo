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

    def test_user_roles_and_permissions(self):
        """Test User model's has_role and has_permission methods."""
        from pakmo.models import User, Person, Role, UserRole, Permission, RolePermission, School
        from werkzeug.security import generate_password_hash

        # 1. Setup data
        # School (optional, for school-specific roles)
        school1 = School(name="Test School One")
        db.session.add(school1)
        db.session.flush()

        # Permissions
        perm_view_reports = Permission(name="reports:view", description="View reports")
        perm_edit_users = Permission(name="users:edit", description="Edit users")
        perm_manage_system = Permission(name="system:manage", description="Manage system")
        db.session.add_all([perm_view_reports, perm_edit_users, perm_manage_system])
        db.session.flush()

        # Roles
        system_admin_role = Role(name="SystemAdmin", school_id=None, description="System Administrator") # System role
        school_teacher_role = Role(name="Teacher", school_id=school1.id, description="School Teacher")
        school_viewer_role = Role(name="Viewer", school_id=school1.id, description="School Viewer")
        db.session.add_all([system_admin_role, school_teacher_role, school_viewer_role])
        db.session.flush()

        # Assign permissions to roles
        # SystemAdmin gets system:manage and users:edit
        db.session.add(RolePermission(role_id=system_admin_role.id, permission_id=perm_manage_system.id))
        db.session.add(RolePermission(role_id=system_admin_role.id, permission_id=perm_edit_users.id))
        # Teacher gets reports:view
        db.session.add(RolePermission(role_id=school_teacher_role.id, permission_id=perm_view_reports.id))
        # Viewer gets reports:view (can also be assigned directly)
        db.session.add(RolePermission(role_id=school_viewer_role.id, permission_id=perm_view_reports.id))

        # Users
        person1 = Person(first_name="Sys", last_name="AdminUser", email="sysadmin@test.com")
        db.session.add(person1)
        db.session.flush()
        sys_admin_user = User(username="sysadm", password_hash=generate_password_hash("pass"), person_id=person1.id)
        db.session.add(sys_admin_user)
        db.session.flush()

        person2 = Person(first_name="Tea", last_name="CherUser", email="teacher@test.com")
        db.session.add(person2)
        db.session.flush()
        teacher_user = User(username="teacher1", password_hash=generate_password_hash("pass"), person_id=person2.id)
        db.session.add(teacher_user)
        db.session.flush()

        person3 = Person(first_name="View", last_name="ErUser", email="viewer@test.com")
        db.session.add(person3)
        db.session.flush()
        viewer_user = User(username="viewer1", password_hash=generate_password_hash("pass"), person_id=person3.id)
        db.session.add(viewer_user)
        db.session.flush()

        person4 = Person(first_name="No", last_name="RoleUser", email="norole@test.com")
        db.session.add(person4)
        db.session.flush()
        no_role_user = User(username="norole", password_hash=generate_password_hash("pass"), person_id=person4.id)
        db.session.add(no_role_user)
        db.session.flush()


        # Assign roles to users
        db.session.add(UserRole(user_id=sys_admin_user.id, role_id=system_admin_role.id))
        db.session.add(UserRole(user_id=teacher_user.id, role_id=school_teacher_role.id))
        # Viewer user gets both Viewer role and also SystemAdmin role to test multiple roles
        db.session.add(UserRole(user_id=viewer_user.id, role_id=school_viewer_role.id))
        db.session.add(UserRole(user_id=viewer_user.id, role_id=system_admin_role.id))

        db.session.commit()

        # 2. Test has_role
        self.assertTrue(sys_admin_user.has_role("SystemAdmin", school_id="__SYSTEM__"))
        self.assertFalse(sys_admin_user.has_role("SystemAdmin", school_id=school1.id)) # SystemAdmin is not school-specific
        self.assertFalse(sys_admin_user.has_role("Teacher")) # Check any school context
        self.assertTrue(sys_admin_user.has_role("SystemAdmin")) # Check any school context (should find system)

        self.assertTrue(teacher_user.has_role("Teacher", school_id=school1.id))
        self.assertFalse(teacher_user.has_role("Teacher", school_id="__SYSTEM__"))
        self.assertTrue(teacher_user.has_role("Teacher")) # Check any school context (finds school1)
        self.assertFalse(teacher_user.has_role("SystemAdmin", school_id="__SYSTEM__"))

        self.assertTrue(viewer_user.has_role("Viewer", school_id=school1.id))
        self.assertTrue(viewer_user.has_role("SystemAdmin", school_id="__SYSTEM__"))
        self.assertTrue(viewer_user.has_role("Viewer")) # Check any
        self.assertTrue(viewer_user.has_role("SystemAdmin")) # Check any

        self.assertFalse(no_role_user.has_role("SystemAdmin"))
        self.assertFalse(no_role_user.has_role("Teacher", school_id=school1.id))

        # 3. Test has_permission
        self.assertTrue(sys_admin_user.has_permission("system:manage"))
        self.assertTrue(sys_admin_user.has_permission("users:edit"))
        self.assertFalse(sys_admin_user.has_permission("reports:view")) # SystemAdmin doesn't have this directly

        self.assertTrue(teacher_user.has_permission("reports:view"))
        self.assertFalse(teacher_user.has_permission("users:edit"))
        self.assertFalse(teacher_user.has_permission("system:manage"))

        # Viewer user has 'reports:view' via Viewer role AND 'users:edit'/'system:manage' via SystemAdmin role
        self.assertTrue(viewer_user.has_permission("reports:view"))
        self.assertTrue(viewer_user.has_permission("users:edit"))
        self.assertTrue(viewer_user.has_permission("system:manage"))

        self.assertFalse(no_role_user.has_permission("reports:view"))
        self.assertFalse(no_role_user.has_permission("system:manage"))

if __name__ == '__main__':
    unittest.main()
