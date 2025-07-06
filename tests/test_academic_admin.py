import unittest
from pakmo import create_app, db
from pakmo.models import (User, Person, Role, UserRole, Permission, RolePermission,
                          School, AcademicPeriod, EducationLevel, Subject, Course as NewCourse,
                          CourseSection, CourseEnrollment, EvaluationType, CourseEvaluation, StudentGrade, Attendance,
                          GradeScale, GradeScaleLevel, SchoolMembership) # Added SchoolMembership
from config import TestingConfig
from werkzeug.security import generate_password_hash
from datetime import date, datetime, timedelta
import html # For unescaping HTML entities

class AcademicAdminTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()

        self.school = School(name="Test University", email="testuni@example.com")
        db.session.add(self.school)
        db.session.commit()

        admin_person = Person(first_name="Acad", last_name="Admin", email="acadadmin@example.com")
        db.session.add(admin_person)
        db.session.flush()

        admin_user = User(username="acadadmin", password_hash=generate_password_hash("adminpass"), person_id=admin_person.id)
        db.session.add(admin_user)

        perm_admin_access = Permission.query.filter_by(name="admin:access").first()
        if not perm_admin_access:
            perm_admin_access = Permission(name="admin:access", description="Admin access")
            db.session.add(perm_admin_access)

        admin_role = Role.query.filter_by(name="Admin", school_id=None).first()
        if not admin_role:
            admin_role = Role(name="Admin", school_id=None, description="General Administrator Role")
            db.session.add(admin_role)
            db.session.flush()
            role_perm = RolePermission(role_id=admin_role.id, permission_id=perm_admin_access.id)
            db.session.add(role_perm)
        elif not RolePermission.query.filter_by(role_id=admin_role.id, permission_id=perm_admin_access.id).first():
            db.session.flush() # Ensure admin_role has an ID if it existed
            role_perm = RolePermission(role_id=admin_role.id, permission_id=perm_admin_access.id)
            db.session.add(role_perm)


        db.session.flush()
        user_admin_role = UserRole(user_id=admin_user.id, role_id=admin_role.id)
        db.session.add(user_admin_role)
        db.session.commit()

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
            'parent_id': 0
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
            'parent_id': 0,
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
        self.assertIn(b'Edit Subject', response.data)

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
        ap = AcademicPeriod(name='Test AP for Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
        subj = Subject(name='Test Subject for Course', school_id=self.school.id, code='CRS-SUB')
        db.session.add_all([ap, subj])
        db.session.commit()

        response = self.client.post('/admin/new-courses/add', data={
            'name': 'Test Course Alpha',
            'school_id': self.school.id,
            'academic_period_id': ap.id,
            'subject_id': subj.id,
            'education_level_id': 0,
            'teacher_person_id': 0,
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
            'academic_period_id': ap2.id,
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
        ap = AcademicPeriod.query.filter_by(name='Test AP for Course').first()
        if not ap:
            ap = AcademicPeriod(name='Test AP for Course', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
            db.session.add(ap)
        subj = Subject.query.filter_by(code='CRS-SUB-ATT').first()
        if not subj:
            subj = Subject(name='Test Subject for Attendance', school_id=self.school.id, code='CRS-SUB-ATT')
            db.session.add(subj)
        db.session.commit()
        course = NewCourse(name='Attendance Course Test', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj.id)
        db.session.add(course)
        db.session.commit()
        section = CourseSection(
            course_id=course.id, school_id=self.school.id,
            academic_period_id=ap.id, section_identifier=section_identifier
        )
        db.session.add(section)
        student_person = Person.query.filter_by(email=student_email).first()
        if not student_person:
            student_person = Person(first_name="Student", last_name="Attend", email=student_email)
            db.session.add(student_person)
        db.session.commit()
        enrollment = CourseEnrollment(
            student_person_id=student_person.id,
            course_id=course.id,
            course_section_id=section.id,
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
        attendance_date_val = date(2024, 3, 15)
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date_val.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        decoded_data = html.unescape(response.data.decode())
        self.assertIn('Mark Attendance for Section', decoded_data)
        self.assertIn(f'Section "{section.section_identifier}"', decoded_data)
        self.assertIn(f'on {attendance_date_val.strftime("%Y-%m-%d")}', decoded_data)
        self.assertIn(student.first_name, decoded_data)
        self.assertIn('status', decoded_data)
        self.assertIn('remarks', decoded_data)

    def test_manage_attendance_submit_attendance(self):
        section, student = self._create_test_course_section_with_student(section_identifier="ATT-S2", student_email="student.submit@example.com")
        attendance_date_val = date(2024, 3, 16)
        self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date_val.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students'
        }, follow_redirects=True)
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date_val.strftime('%Y-%m-%d'),
            'students_attendance-0-student_person_id': student.id,
            'students_attendance-0-status': 'late',
            'students_attendance-0-remarks': 'Arrived 10 mins late',
            'submit_save': 'Save Attendance'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'Attendance for {attendance_date_val.strftime("%Y-%m-%d")} saved successfully.', html.unescape(response.data.decode()))
        attendance_record = Attendance.query.filter_by(
            course_section_id=section.id,
            student_person_id=student.id,
            attendance_date=attendance_date_val
        ).first()
        self.assertIsNotNone(attendance_record)
        self.assertEqual(attendance_record.status, 'late')
        self.assertEqual(attendance_record.remarks, 'Arrived 10 mins late')

    def test_manage_attendance_prefills_existing_data(self):
        section, student = self._create_test_course_section_with_student(section_identifier="ATT-S3", student_email="student.prefill@example.com")
        attendance_date_val = date(2024, 3, 17)
        existing_att = Attendance(
            course_section_id=section.id,
            student_person_id=student.id,
            attendance_date=attendance_date_val,
            status='absent',
            remarks='Sick leave'
        )
        db.session.add(existing_att)
        db.session.commit()
        response = self.client.post('/admin/attendance/manage', data={
            'course_section_id': section.id,
            'attendance_date': attendance_date_val.strftime('%Y-%m-%d'),
            'submit_select': 'Load Students'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        decoded_data = html.unescape(response.data.decode())
        self.assertIn('Mark Attendance for Section', decoded_data)
        self.assertIn('<option selected value="absent">', decoded_data, msg="Selected option for 'absent' not found.")
        self.assertIn('Sick leave', decoded_data)

    # --- Student Academic Performance Report Tests ---
    def _setup_student_for_performance_report(self):
        ap = AcademicPeriod.query.filter_by(name='Test AP for Student Perf Report').first()
        if not ap:
            ap = AcademicPeriod(name='Test AP for Student Perf Report', school_id=self.school.id, start_date=date(2024,1,1), end_date=date(2024,12,31))
            db.session.add(ap)
        subj_perf = Subject.query.filter_by(code='PERF101').first()
        if not subj_perf:
            subj_perf = Subject(name='Performance Subject', school_id=self.school.id, code='PERF101')
            db.session.add(subj_perf)
        db.session.commit()
        course_perf = NewCourse(name='Student Perf Course', school_id=self.school.id, academic_period_id=ap.id, subject_id=subj_perf.id)
        db.session.add(course_perf)
        db.session.commit()
        section_perf = CourseSection(course_id=course_perf.id, school_id=self.school.id, academic_period_id=ap.id, section_identifier="SP-S1")
        db.session.add(section_perf)
        student_perf = Person(first_name="StudentPerf", last_name="Reportee", email="studentperf@example.com")
        db.session.add(student_perf)
        db.session.commit() # Commit student to get ID

        # Add SchoolMembership to make the student "active"
        student_membership = SchoolMembership(
            person_id=student_perf.id,
            school_id=self.school.id,
            role='student',
            status='active',
            start_date=date(2024, 1, 1)
        )
        db.session.add(student_membership)
        db.session.commit()

        enrollment_perf = CourseEnrollment(
            student_person_id=student_perf.id, course_id=course_perf.id, course_section_id=section_perf.id,
            school_id=self.school.id, enrollment_date=date(2024,1,15), status='enrolled', final_grade="85"
        )
        db.session.add(enrollment_perf)
        eval_type_exam = EvaluationType.query.filter_by(name="Exam Student Perf").first()
        if not eval_type_exam:
            eval_type_exam = EvaluationType(name="Exam Student Perf", school_id=self.school.id, default_weight=0.6)
            db.session.add(eval_type_exam)
            db.session.commit()
        course_eval1 = CourseEvaluation(course_id=course_perf.id, evaluation_type_id=eval_type_exam.id, name="Midterm Perf", max_score=100, weight_in_course=0.4)
        course_eval2 = CourseEvaluation(course_id=course_perf.id, evaluation_type_id=eval_type_exam.id, name="Final Perf", max_score=100, weight_in_course=0.6)
        db.session.add_all([course_eval1, course_eval2])
        db.session.commit()
        grade1 = StudentGrade(course_enrollment_id=enrollment_perf.id, course_evaluation_id=course_eval1.id, numeric_score=80)
        grade2 = StudentGrade(course_enrollment_id=enrollment_perf.id, course_evaluation_id=course_eval2.id, numeric_score=90)
        db.session.add_all([grade1, grade2])
        db.session.commit()
        return student_perf, ap, course_perf

    def test_student_performance_report_selection_page_loads(self):
        response = self.client.get('/admin/reports/student-performance')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Student Academic Performance Report', response.data)
        self.assertIn(b'Select Report Criteria', response.data)

    def test_student_performance_report_generates_with_data(self):
        student, academic_period, course = self._setup_student_for_performance_report()
        response = self.client.post('/admin/reports/student-performance', data={
            'student_person_id': student.id,
            'academic_period_id': academic_period.id,
            'submit': 'Generate Report'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        decoded_data = html.unescape(response.data.decode())
        self.assertIn(f'Report for: {student.first_name} {student.last_name}', decoded_data)
        self.assertIn(course.name, decoded_data)
        self.assertIn("Midterm Perf", decoded_data)
        self.assertIn("80", decoded_data)

    def test_student_performance_report_csv_export(self):
        student, academic_period, _ = self._setup_student_for_performance_report()
        response = self.client.get(f'/admin/reports/student-performance/export/csv?student_person_id={student.id}&academic_period_id={academic_period.id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'text/csv')
        self.assertTrue(response.headers['Content-Disposition'].startswith(f'attachment; filename=student_{student.id}_performance_period_{academic_period.id}'))
        csv_data = response.data.decode('utf-8')
        self.assertIn("Student Name,Student ID", csv_data)
        self.assertIn(f"{student.first_name} {student.last_name},{student.id}", csv_data)
        self.assertIn("Student Perf Course", csv_data)
        self.assertIn("Midterm Perf,Exam Student Perf,80,100", csv_data)

    def test_student_performance_report_pdf_export(self):
        student, academic_period, _ = self._setup_student_for_performance_report()
        response = self.client.get(f'/admin/reports/student-performance/export/pdf?student_person_id={student.id}&academic_period_id={academic_period.id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'application/pdf')
        self.assertTrue(response.headers['Content-Disposition'].startswith(f'attachment; filename=student_{student.id}_performance_report_period_{academic_period.id}'))
        self.assertTrue(len(response.data) > 500, "PDF content seems too small")

    # --- Course Performance Analysis Report Tests ---
    def _setup_course_for_performance_report(self):
        # from pakmo.models import CourseSection, CourseEnrollment, EvaluationType, CourseEvaluation, StudentGrade, GradeScale, GradeScaleLevel # Already imported at class level

        # Academic Period
        ap_course_perf = AcademicPeriod.query.filter_by(name='Course Perf AP').first()
        if not ap_course_perf:
            ap_course_perf = AcademicPeriod(name='Course Perf AP', school_id=self.school.id, start_date=date(2024, 8, 1), end_date=date(2024, 12, 20))
            db.session.add(ap_course_perf)

        # Subject
        subj_course_perf = Subject.query.filter_by(code='CRSPERF').first()
        if not subj_course_perf:
            subj_course_perf = Subject(name='Course Performance Analysis Subject', school_id=self.school.id, code='CRSPERF')
            db.session.add(subj_course_perf)

        # Grade Scale for Pass/Fail
        grade_scale_pf = GradeScale.query.filter_by(name="Pass/Fail PF Test Scale").first()
        if not grade_scale_pf:
            grade_scale_pf = GradeScale(name="Pass/Fail PF Test Scale", school_id=self.school.id, scale_type="pass_fail")
            db.session.add(grade_scale_pf)
            db.session.flush()
            pass_level = GradeScaleLevel(grade_scale_id=grade_scale_pf.id, label="Pass", numeric_value=1, min_score_inclusive=50, is_passing_grade=True)
            fail_level = GradeScaleLevel(grade_scale_id=grade_scale_pf.id, label="Fail", numeric_value=0, max_score_exclusive=50, is_passing_grade=False)
            db.session.add_all([pass_level, fail_level])

        db.session.commit()

        # Course
        course = NewCourse(name='Comprehensive Course Analysis', school_id=self.school.id, academic_period_id=ap_course_perf.id, subject_id=subj_course_perf.id)
        db.session.add(course)
        db.session.commit()

        # Sections
        section1 = CourseSection(course_id=course.id, school_id=self.school.id, academic_period_id=ap_course_perf.id, section_identifier="CPA-S1")
        section2 = CourseSection(course_id=course.id, school_id=self.school.id, academic_period_id=ap_course_perf.id, section_identifier="CPA-S2")
        db.session.add_all([section1, section2])

        # Students
        student1 = Person(first_name="Alice", last_name="Analytics", email="alice.analytics@example.com")
        student2 = Person(first_name="Bob", last_name="Benchmark", email="bob.benchmark@example.com")
        student3 = Person(first_name="Charlie", last_name="Charts", email="charlie.charts@example.com")
        db.session.add_all([student1, student2, student3])
        db.session.commit() # Commit students to get IDs

        # Add SchoolMemberships
        for p_student in [student1, student2, student3]:
            membership = SchoolMembership(
                person_id=p_student.id,
                school_id=self.school.id,
                role='student',
                status='active',
                start_date=date(2024, 1, 1)
            )
            db.session.add(membership)
        db.session.commit()

        # Enrollments
        enr1 = CourseEnrollment(student_person_id=student1.id, course_id=course.id, course_section_id=section1.id, school_id=self.school.id, status='completed', final_grade="75") # Pass
        enr2 = CourseEnrollment(student_person_id=student2.id, course_id=course.id, course_section_id=section1.id, school_id=self.school.id, status='completed', final_grade="45") # Fail
        enr3 = CourseEnrollment(student_person_id=student3.id, course_id=course.id, course_section_id=section2.id, school_id=self.school.id, status='completed', final_grade="90") # Pass
        db.session.add_all([enr1, enr2, enr3])

        eval_type = EvaluationType.query.filter_by(name="Final Exam CPA").first()
        if not eval_type:
            eval_type = EvaluationType(name="Final Exam CPA", school_id=self.school.id)
            db.session.add(eval_type)
            db.session.commit()

        course_eval_final = CourseEvaluation(course_id=course.id, evaluation_type_id=eval_type.id, name="Course Final", max_score=100, grade_scale_id=grade_scale_pf.id)
        db.session.add(course_eval_final)
        db.session.commit()

        pass_level_obj = GradeScaleLevel.query.filter_by(grade_scale_id=grade_scale_pf.id, label="Pass").one()
        fail_level_obj = GradeScaleLevel.query.filter_by(grade_scale_id=grade_scale_pf.id, label="Fail").one()

        db.session.add(StudentGrade(course_enrollment_id=enr1.id, course_evaluation_id=course_eval_final.id, numeric_score=75, grade_scale_level_id=pass_level_obj.id))
        db.session.add(StudentGrade(course_enrollment_id=enr2.id, course_evaluation_id=course_eval_final.id, numeric_score=45, grade_scale_level_id=fail_level_obj.id))
        db.session.add(StudentGrade(course_enrollment_id=enr3.id, course_evaluation_id=course_eval_final.id, numeric_score=90, grade_scale_level_id=pass_level_obj.id))

        db.session.commit()
        return course, ap_course_perf, section1

    def test_course_performance_report_selection_page_loads(self):
        response = self.client.get('/admin/reports/course-performance')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Course Performance Analysis', response.data)
        self.assertIn(b'Select Report Criteria', response.data)

    def test_course_performance_report_generates_with_data(self):
        course, ap, _ = self._setup_course_for_performance_report()
        response = self.client.post('/admin/reports/course-performance', data={
            'course_id': course.id,
            'academic_period_id': ap.id,
            'submit': 'Generate Report'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        decoded_data = html.unescape(response.data.decode())
        self.assertIn(f'Performance Report for: {course.name}', decoded_data)
        self.assertIn('Total Enrollments:', decoded_data)
        self.assertIn('3', decoded_data)
        self.assertIn('Average Final Grade:', decoded_data)
        self.assertIn('70.00', decoded_data)
        self.assertIn('Pass Rate:', decoded_data)
        self.assertIn('66.67%', decoded_data)
        self.assertIn('Grade Distribution', decoded_data)
        self.assertIn('Pass', decoded_data)
        self.assertIn('Fail', decoded_data)

    def test_course_performance_report_csv_export(self):
        course, ap, _ = self._setup_course_for_performance_report()
        response = self.client.get(f'/admin/reports/course-performance/export/csv?course_id={course.id}&academic_period_id={ap.id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'text/csv')
        self.assertTrue(response.headers['Content-Disposition'].startswith(f'attachment; filename=course_{course.id}_performance_period_{ap.id}'))

        csv_data = response.data.decode('utf-8')
        self.assertIn(f"Course Name,{course.name}", csv_data)
        self.assertIn("Total Enrollments,3", csv_data)
        self.assertIn("Average Final Grade,70.00", csv_data)
        self.assertIn("Pass Rate,66.67%", csv_data)
        self.assertIn("Grade/Label,Count,Percentage", csv_data)
        self.assertIn("Pass,2,", csv_data)

    def test_course_performance_report_pdf_export(self):
        course, ap, _ = self._setup_course_for_performance_report()
        response = self.client.get(f'/admin/reports/course-performance/export/pdf?course_id={course.id}&academic_period_id={ap.id}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, 'application/pdf')
        self.assertTrue(response.headers['Content-Disposition'].startswith(f'attachment; filename=course_{course.id}_performance_report_period_{ap.id}'))
        self.assertTrue(len(response.data) > 500, "PDF content seems too small")


if __name__ == '__main__':
    unittest.main()
