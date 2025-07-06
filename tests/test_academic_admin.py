import unittest
from pakmo import create_app, db
from pakmo.models import User, Person, Role, UserRole, Permission, RolePermission, School, AcademicPeriod, EducationLevel, Subject, Course as NewCourse
from config import TestingConfig
from werkzeug.security import generate_password_hash
from datetime import date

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
        self.assertIn(b'Academic period &#34;Test Fall 2024&#34; added successfully.', response.data)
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
        self.assertIn(b'Academic period "Updated AP Name" updated successfully.', response.data)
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
        self.assertIn(b'Academic period "Delete Me AP" deleted successfully.', response.data)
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
        self.assertIn(b'Education level "Test Grade 1" added successfully.', response.data)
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
        self.assertIn(b'Education level "Updated Level Name" updated successfully.', response.data)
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
        self.assertIn(b'Education level "Delete Me Level" deleted successfully.', response.data)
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
        self.assertIn(b'Subject "Test Mathematics" added successfully.', response.data)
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
        self.assertIn(b'Subject "Updated Subject Name" updated successfully.', response.data)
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
        self.assertIn(b'Subject "Delete Me Subject" deleted successfully.', response.data)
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
        self.assertIn(b'Course "Test Course Alpha" added successfully.', response.data)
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
        self.assertIn(b'Course "Updated Course Name" updated successfully.', response.data)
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
        self.assertIn(b'Course "Delete Me Course" deleted successfully.', response.data)
        deleted_course = NewCourse.query.get(course_id)
        self.assertIsNone(deleted_course)

if __name__ == '__main__':
    unittest.main()
