import unittest
from pakmo import create_app, db
from pakmo.models import User, Department
from config import TestingConfig
from werkzeug.security import check_password_hash

class AuthTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()

        # Create a department for registration
        self.department = Department(name="Test Department")
        db.session.add(self.department)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_registration_page_loads(self):
        response = self.client.get('/auth/register')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Register', response.data)

    def test_successful_registration_and_login(self):
        # Test registration
        response_register = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'test@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
            'department_id': self.department.id
        }, follow_redirects=True)
        self.assertEqual(response_register.status_code, 200) # Should redirect to login
        self.assertIn(b'Your account has been created!', response_register.data)

        user = User.query.filter_by(email='test@example.com').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.first_name, 'Test')
        self.assertEqual(user.department_id, self.department.id)
        self.assertTrue(check_password_hash(user.password_hash, 'password123'))

        # Test login with new credentials
        response_login = self.client.post('/auth/login', data={
            'email': 'test@example.com',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response_login.status_code, 200) # Should redirect to index
        self.assertIn(b'Logged in successfully.', response_login.data)
        # Check if redirected to a page that indicates login (e.g., Home or Dashboard)
        # This depends on the main.index content or if it shows username
        self.assertIn(b'Logout', response_login.data) # A common indicator of being logged in

    def test_registration_duplicate_email(self):
        # Create a user first
        user = User(first_name='Existing', last_name='User', email='exists@example.com',
                    password_hash='hashedpassword', department_id=self.department.id, role='Student')
        db.session.add(user)
        db.session.commit()

        response = self.client.post('/auth/register', data={
            'first_name': 'New',
            'last_name': 'User',
            'email': 'exists@example.com', # Duplicate email
            'password': 'password123',
            'confirm_password': 'password123',
            'department_id': self.department.id
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on registration page
        self.assertIn(b'Email already exists.', response.data) # Assuming RegistrationForm has such a validator

    def test_registration_password_mismatch(self):
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'mismatch@example.com',
            'password': 'password123',
            'confirm_password': 'password456', # Mismatched password
            'department_id': self.department.id
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on registration page
        self.assertIn(b'Passwords must match', response.data)

    def test_registration_missing_fields(self):
        # Missing email
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'password': 'password123',
            'confirm_password': 'password123',
            'department_id': self.department.id
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This field is required.', response.data) # Default WTForms message for DataRequired

        # Missing department
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This field is required.', response.data) # For SelectField with DataRequired and no data

if __name__ == '__main__':
    unittest.main()
