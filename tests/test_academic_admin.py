import unittest
from pakmo import create_app, db
from pakmo.models import User, Person, Role, UserRole, Permission, RolePermission, School, AcademicPeriod, EducationLevel, Subject, Course as NewCourse
from config import TestingConfig
from werkzeug.security import generate_password_hash
from datetime import date
import html # Added for unescaping HTML entities in flash messages

class AcademicAdminTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()

        # Create a default school
        self.school = School(name="Test University", email="testuni@example.com")
        db.session.add(self.school)
        db.session.commit()

        # Create an admin user and log them in
        admin_person = Person(first_name="Acad", last_name="Admin", email="acadadmin@example.com")
        db.session.add(admin_person)
        db.session.flush()

        admin_user = User(username="acadadmin", password_hash=generate_password_hash("adminpass"), person_id=admin_person.id)
        db.session.add(admin_user)

        # Create SystemAdmin role and assign permissions (simplified for test setup)
        # In a real scenario, ensure these permissions allow access to academic admin routes
        perm_admin_access = Permission(name="admin:access", description="Admin access")
        db.session.add(perm_admin_access)
        # db.session.flush() # Not strictly needed before admin_role if not immediately used by it

        # Create a role named "Admin" as expected by the current decorator
        admin_role = Role.query.filter_by(name="Admin", school_id=None).first()
        if not admin_role:
            admin_role = Role(name="Admin", school_id=None, description="General Administrator Role")
            db.session.add(admin_role)
            # Link the 'admin:access' permission to this 'Admin' role
            db.session.flush() # Ensure admin_role has an ID
            role_perm = RolePermission(role_id=admin_role.id, permission_id=perm_admin_access.id)
            db.session.add(role_perm)

        db.session.flush() # Ensure admin_user and admin_role have IDs

        # Link user to role
        user_admin_role = UserRole(user_id=admin_user.id, role_id=admin_role.id)
        db.session.add(user_admin_role)

        db.session.commit()

        # Login the admin user
        self.client.post('/auth/login', data={
            'username': 'acadadmin',
            'password': 'adminpass'
        }, follow_redirects=True)

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # --- Academic Period Tests ---
    def test_list_academic_periods_page_loads(self):
        response = self.client.get('/admin/academic-periods')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Academic Periods', response.data)

    def test_add_academic_period_page_loads(self):
        response = self.client.get('/admin/academic-periods/add')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Add Academic Period', response.data)

    def test_add_academic_period(self):
        response = self.client.post('/admin/academic-periods/add', data={
            'name': 'Test Fall 2024',
            'school_id': self.school.id,
            'start_date': '2024-09-01',
            'end_date': '2024-12-15',
            'parent_id': 0 # Assuming 0 means no parent
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Academic period "Test Fall 2024" added successfully.', html.unescape(response.data.decode()))
        period = AcademicPeriod.query.filter_by(name='Test Fall 2024').first()
        self.assertIsNotNone(period)
        self.assertEqual(period.school_id, self.school.id)

    def test_edit_academic_period_page_loads(self):
        period = AcademicPeriod(name='Edit Period', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,5,1))
        db.session.add(period)
        db.session.commit()
        response = self.client.get(f'/admin/academic-periods/{period.id}/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Edit Academic Period', response.data)
        self.assertIn(b'Edit Period', response.data)

    def test_edit_academic_period(self):
        period = AcademicPeriod(name='Original AP Name', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,5,1))
        db.session.add(period)
        db.session.commit()
        response = self.client.post(f'/admin/academic-periods/{period.id}/edit', data={
            'name': 'Updated AP Name',
            'school_id': self.school.id,
            'start_date': '2024-01-02',
            'end_date': '2024-05-02',
            'parent_id': 0
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Academic period "Updated AP Name" updated successfully.', html.unescape(response.data.decode()))
        updated_period = AcademicPeriod.query.get(period.id)
        self.assertEqual(updated_period.name, 'Updated AP Name')
        self.assertEqual(updated_period.start_date, date(2024,1,2))

    def test_delete_academic_period(self):
        period = AcademicPeriod(name='Delete Me AP', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,5,1))
        db.session.add(period)
        db.session.commit()
        period_id = period.id
        response = self.client.post(f'/admin/academic-periods/{period_id}/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Academic period "Delete Me AP" deleted successfully.', html.unescape(response.data.decode()))
        deleted_period = AcademicPeriod.query.get(period_id)
        self.assertIsNone(deleted_period)

    # --- Education Level Tests ---
    def test_list_education_levels_page_loads(self):
        response = self.client.get('/admin/education-levels')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Education Levels', response.data)

    def test_add_education_level_page_loads(self):
        response = self.client.get('/admin/education-levels/add')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Add Education Level', response.data)

    def test_add_education_level(self):
        response = self.client.post('/admin/education-levels/add', data={
            'name': 'Test Grade 1',
            'school_id': self.school.id,
            'level_type_name': 'Grade',
            'parent_id': 0, # No parent
            'is_enrollable': True
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Education level "Test Grade 1" added successfully.', html.unescape(response.data.decode()))
        level = EducationLevel.query.filter_by(name='Test Grade 1').first()
        self.assertIsNotNone(level)
        self.assertTrue(level.is_enrollable)

    def test_edit_education_level_page_loads(self):
        level = EducationLevel(name='Edit Level', school_id=self.school.id, level_type_name='Cycle')
        db.session.add(level)
        db.session.commit()
        response = self.client.get(f'/admin/education-levels/{level.id}/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Edit Education Level', response.data)
        self.assertIn(b'Edit Level', response.data)

    def test_edit_education_level(self):
        level = EducationLevel(name='Original Level Name', school_id=self.school.id, level_type_name='Cycle', is_enrollable=False)
        db.session.add(level)
        db.session.commit()
        response = self.client.post(f'/admin/education-levels/{level.id}/edit', data={
            'name': 'Updated Level Name',
            'school_id': self.school.id,
            'level_type_name': 'Stage',
            'parent_id': 0,
            'is_enrollable': True
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Education level "Updated Level Name" updated successfully.', html.unescape(response.data.decode()))
        updated_level = EducationLevel.query.get(level.id)
        self.assertEqual(updated_level.name, 'Updated Level Name')
        self.assertEqual(updated_level.level_type_name, 'Stage')
        self.assertTrue(updated_level.is_enrollable)

    def test_delete_education_level(self):
        level = EducationLevel(name='Delete Me Level', school_id=self.school.id)
        db.session.add(level)
        db.session.commit()
        level_id = level.id
        response = self.client.post(f'/admin/education-levels/{level_id}/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Education level "Delete Me Level" deleted successfully.', html.unescape(response.data.decode()))
        deleted_level = EducationLevel.query.get(level_id)
        self.assertIsNone(deleted_level)

    # --- Subject Tests ---
    def test_list_subjects_page_loads(self):
        response = self.client.get('/admin/subjects')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Subjects', response.data)

    def test_add_subject_page_loads(self):
        response = self.client.get('/admin/subjects/add')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Add Subject', response.data)

    def test_add_subject(self):
        response = self.client.post('/admin/subjects/add', data={
            'name': 'Test Mathematics',
            'school_id': self.school.id,
            'code': 'MATH101'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Subject "Test Mathematics" added successfully.', html.unescape(response.data.decode()))
        subject = Subject.query.filter_by(name='Test Mathematics').first()
        self.assertIsNotNone(subject)
        self.assertEqual(subject.code, 'MATH101')

    def test_edit_subject_page_loads(self):
        subject = Subject(name='Edit Subject', school_id=self.school.id, code='SUBJ1')
        db.session.add(subject)
        db.session.commit()
        response = self.client.get(f'/admin/subjects/{subject.id}/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Edit Subject', response.data)
        self.assertIn(b'Edit Subject', response.data) # Check subject name in form

    def test_edit_subject(self):
        subject = Subject(name='Original Subject Name', school_id=self.school.id, code='ORIGS1')
        db.session.add(subject)
        db.session.commit()
        response = self.client.post(f'/admin/subjects/{subject.id}/edit', data={
            'name': 'Updated Subject Name',
            'school_id': self.school.id,
            'code': 'UPDS1'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Subject "Updated Subject Name" updated successfully.', html.unescape(response.data.decode()))
        updated_subject = Subject.query.get(subject.id)
        self.assertEqual(updated_subject.name, 'Updated Subject Name')
        self.assertEqual(updated_subject.code, 'UPDS1')

    def test_delete_subject(self):
        subject = Subject(name='Delete Me Subject', school_id=self.school.id)
        db.session.add(subject)
        db.session.commit()
        subject_id = subject.id
        response = self.client.post(f'/admin/subjects/{subject_id}/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Subject "Delete Me Subject" deleted successfully.', html.unescape(response.data.decode()))
        deleted_subject = Subject.query.get(subject_id)
        self.assertIsNone(deleted_subject)

    # --- NewCourse Tests (courses_new table) ---
    def test_list_new_courses_page_loads(self):
        response = self.client.get('/admin/new-courses')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Courses (New)', response.data)

    def test_add_new_course_page_loads(self):
        response = self.client.get('/admin/new-courses/add')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Add New Course', response.data)

    def test_add_new_course(self):
        # Prerequisites for a course
        ap = AcademicPeriod(name='Test AP for Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
        subj = Subject(name='Test Subject for Course', school_id=self.school.id, code='CRS-SUB')
        db.session.add_all([ap, subj])
        db.session.commit()

        response = self.client.post('/admin/new-courses/add', data={
            'name': 'Test Course Alpha',
            'school_id': self.school.id,
            'academic_period_id': ap.id,
            'subject_id': subj.id,
            'education_level_id': 0, # No specific level
            'teacher_person_id': 0, # No specific teacher
            'description': 'A test course for alpha phase.'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Course "Test Course Alpha" added successfully.', html.unescape(response.data.decode()))
        course = NewCourse.query.filter_by(name='Test Course Alpha').first()
        self.assertIsNotNone(course)
        self.assertEqual(course.description, 'A test course for alpha phase.')
        self.assertEqual(course.academic_period_id, ap.id)
        self.assertEqual(course.subject_id, subj.id)

    def test_edit_new_course_page_loads(self):
        ap = AcademicPeriod(name='AP for Edit Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
        subj = Subject(name='Subj for Edit Course', school_id=self.school.id, code='EDC-SUB')
        db.session.add_all([ap, subj])
        db.session.commit()
        course = NewCourse(name='Edit This Course', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj.id)
        db.session.add(course)
        db.session.commit()

        response = self.client.get(f'/admin/new-courses/{course.id}/edit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Edit New Course', response.data)
        self.assertIn(b'Edit This Course', response.data)

    def test_edit_new_course(self):
        ap = AcademicPeriod(name='AP Original', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
        subj = Subject(name='Subj Original', school_id=self.school.id, code='ORIGC-SUB')
        ap2 = AcademicPeriod(name='AP Updated', school_id=self.school.id, start_date=date(2025,1,1), end_date=date(2025,12,31))

        db.session.add_all([ap, subj, ap2])
        db.session.commit()
        course = NewCourse(name='Original Course Name', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj.id, description="Original Desc")
        db.session.add(course)
        db.session.commit()

        response = self.client.post(f'/admin/new-courses/{course.id}/edit', data={
            'name': 'Updated Course Name',
            'school_id': self.school.id,
            'academic_period_id': ap2.id, # Change academic period
            'subject_id': subj.id,
            'education_level_id': 0,
            'teacher_person_id': 0,
            'description': 'Updated Description.'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Course "Updated Course Name" updated successfully.', html.unescape(response.data.decode()))
        updated_course = NewCourse.query.get(course.id)
        self.assertEqual(updated_course.name, 'Updated Course Name')
        self.assertEqual(updated_course.description, 'Updated Description.')
        self.assertEqual(updated_course.academic_period_id, ap2.id)

    def test_delete_new_course(self):
        ap = AcademicPeriod(name='AP for Delete Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
        subj = Subject(name='Subj for Delete Course', school_id=self.school.id, code='DELC-SUB')
        db.session.add_all([ap, subj])
        db.session.commit()
        course = NewCourse(name='Delete Me Course', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj.id)
        db.session.add(course)
        db.session.commit()
        course_id = course.id

        response = self.client.post(f'/admin/new-courses/{course_id}/delete', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Course "Delete Me Course" deleted successfully.', html.unescape(response.data.decode()))
        deleted_course = NewCourse.query.get(course_id)
        self.assertIsNone(deleted_course)

    # --- Attendance Management Tests ---
    def _create_test_course_section_with_student(self, section_identifier="ATT-S1", student_email="student.attend@example.com"):
        """Helper to create a course, section, student, and enrollment for attendance tests."""
        from pakmo.models import CourseSection, CourseEnrollment # Local import for helper

        ap = AcademicPeriod.query.filter_by(name='Test AP for Course').first()
        if not ap:
            ap = AcademicPeriod(name='Test AP for Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
            db.session.add(ap)

        subj = Subject.query.filter_by(code='CRS-SUB-ATT').first()
        if not subj:
            subj = Subject(name='Test Subject for Attendance', school_id=self.school.id, code='CRS-SUB-ATT')
            db.session.add(subj)

        db.session.commit() # Commit AP and Subject before Course

        course = NewCourse(name='Attendance Course Test', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj.id)
        db.session.add(course)
        db.session.commit() # Commit course before section

        section = CourseSection(
            course_id=course.id, school_id=self.school.id,
            academic_period_id=ap.id, section_identifier=section_identifier
        )
        db.session.add(section)

        student_person = Person.query.filter_by(email=student_email).first()
        if not student_person:
            student_person = Person(first_name="Student", last_name="Attend", email=student_email)
            db.session.add(student_person)

        db.session.commit() # Commit section and person before enrollment

        enrollment = CourseEnrollment(
            student_person_id=student_person.id,
            course_id=course.id,
            course_section_id=section.id, # Enroll in specific section
            school_id=self.school.id,
            enrollment_date=date(2024,1,10),
            status='enrolled'
        )
        db.session.add(enrollment)
        db.session.commit()
        return section, student_person

    def test_manage_attendance_page_loads(self):
        response = self.client.get('/admin/attendance/manage')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Manage Attendance', response.data)
        self.assertIn(b'Select Course Section and Date', response.data)

    def test_manage_attendance_select_section_and_date(self):
        section, student = self._create_test_course_section_with_student()

        attendance_date = date(2024, 3, 15)
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students' # Name of the submit button
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Mark Attendance for Section', response.data)
        self.assertIn(f'Section "{section.section_identifier}"'.encode('utf-8'), response.data)
        self.assertIn(f'on {attendance_date.strftime("%Y-%m-%d")}'.encode('utf-8'), response.data)
        self.assertIn(student.first_name.encode('utf-8'), response.data)
        self.assertIn(b'status', response.data) # Check for status dropdown
        self.assertIn(b'remarks', response.data) # Check for remarks field

    def test_manage_attendance_submit_attendance(self):
        from pakmo.models import Attendance # Local import
        section, student = self._create_test_course_section_with_student(section_identifier="ATT-S2", student_email="student.submit@example.com")

        attendance_date = date(2024, 3, 16)

        # First, load the form to get student IDs in the context of the form
        self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students'
        }, follow_redirects=True)

        # Now submit the attendance data
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id, # Hidden field
            'attendance_date': attendance_date.strftime('%Y-%m-%d'), # Hidden field
            'students_attendance-0-student_person_id': student.id,
            'students_attendance-0-status': 'late',
            'students_attendance-0-remarks': 'Arrived 10 mins late',
            'submit_save': 'Save Attendance' # Name of the save button
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(f'Attendance for {attendance_date.strftime("%Y-%m-%d")} saved successfully.'.encode('utf-8'), response.data)

        attendance_record = Attendance.query.filter_by(
            course_section_id=section.id,
            student_person_id=student.id,
            attendance_date=attendance_date
        ).first()
        self.assertIsNotNone(attendance_record)
        self.assertEqual(attendance_record.status, 'late')
        self.assertEqual(attendance_record.remarks, 'Arrived 10 mins late')

    def test_manage_attendance_prefills_existing_data(self):
        from pakmo.models import Attendance # Local import
        section, student = self._create_test_course_section_with_student(section_identifier="ATT-S3", student_email="student.prefill@example.com")

        attendance_date = date(2024, 3, 17)

        # Create an existing attendance record
        existing_att = Attendance(
            course_section_id=section.id,
            student_person_id=student.id,
            attendance_date=attendance_date,
            status='absent',
            remarks='Sick leave'
        )
        db.session.add(existing_att)
        db.session.commit()

        # Load the attendance page for this section and date
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Mark Attendance for Section', response.data)
        # Check if the form field for status is pre-filled with 'absent'
        # This is tricky to check directly in HTML for select, but we can check if 'selected' attribute is near 'absent'
        # A more robust check might involve parsing HTML or ensuring the value is present in the input field if it were text.
        # For select, we check if the option 'absent' is marked as selected.
        self.assertIn(f'<option selected value="absent">'.encode('utf-8'), response.data)
        self.assertIn(b'Sick leave', response.data) # Check if remarks are pre-filled


if __name__ == '__main__':
    unittest.main()
