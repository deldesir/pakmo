import unittest
from pakmo import create_app, db
from pakmo.models import User, Person #, OrganizationalUnit # Updated imports
from config import TestingConfig
from werkzeug.security import check_password_hash

class AuthTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all() # Creates tables based on new models
        self.client = self.app.test_client()

        # Create a department for registration - Commented out as department_id removed from RegistrationForm
        # self.department = OrganizationalUnit(name="Test Org Unit")
        # db.session.add(self.department)
        # db.session.commit()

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
            'username': 'testuser',
            'email': 'test@example.com', # This is for Person.email
            'password': 'password123',
            'confirm_password': 'password123'
            # 'department_id': self.department.id # Removed
        }, follow_redirects=True)
        self.assertEqual(response_register.status_code, 200) # Should redirect to login
        self.assertIn(b'Your account has been created!', response_register.data) # Check flash message

        # Verify Person creation
        person = Person.query.filter_by(email='test@example.com').first()
        self.assertIsNotNone(person)
        self.assertEqual(person.first_name, 'Test')
        self.assertEqual(person.last_name, 'User')

        # Verify User creation and link to Person
        user = User.query.filter_by(username='testuser').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.person_id, person.id)
        self.assertTrue(check_password_hash(user.password_hash, 'password123'))
        # self.assertEqual(user.department_id, self.department.id) # Removed

        # Test login with new credentials (using username)
        response_login = self.client.post('/auth/login', data={
            'username': 'testuser', # Changed from email
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response_login.status_code, 200) # Should redirect to index
        self.assertIn(b'Logged in successfully.', response_login.data)
        # Check if redirected to a page that indicates login (e.g., Home or Dashboard)
        # This depends on the main.index content or if it shows username
        self.assertIn(b'Logout', response_login.data) # A common indicator of being logged in

    def test_registration_duplicate_email(self):
        # Create a Person first with the email
        person = Person(first_name='Existing', last_name='Person', email='exists@example.com')
        db.session.add(person)
        db.session.commit()

        response = self.client.post('/auth/register', data={
            'first_name': 'New',
            'last_name': 'User',
            'username': 'newuser',
            'email': 'exists@example.com', # Duplicate Person email
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on registration page
        self.assertIn(b'Email address already registered to a person.', response.data)

    def test_registration_duplicate_username(self):
        # Create a Person and User with the username
        person = Person(first_name='Some', last_name='Person', email='someperson@example.com')
        db.session.add(person)
        db.session.flush() # Get person.id
        user = User(username='existinguser', password_hash='hashedpassword', person_id=person.id)
        db.session.add(user)
        db.session.commit()

        response = self.client.post('/auth/register', data={
            'first_name': 'Another',
            'last_name': 'User',
            'username': 'existinguser', # Duplicate username
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on registration page
        self.assertIn(b'Username already exists.', response.data)

    def test_registration_password_mismatch(self):
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'username': 'testuserpass',
            'email': 'mismatch@example.com',
            'password': 'password123',
            'confirm_password': 'password456', # Mismatched password
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on registration page
        self.assertIn(b'Passwords must match', response.data)

    def test_registration_missing_fields(self):
        # Missing email
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'username': 'testmissing', # Provide username
            'password': 'password123',
            'confirm_password': 'password123'
            # Email is missing
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This field is required.', response.data)
        # Check that the error message is associated with the email field if possible,
        # or that the form indicates an error near the email field.
        # For now, just checking "This field is required." is a good start.

        # Missing username
        response = self.client.post('/auth/register', data={
            'first_name': 'Test',
            'last_name': 'User',
            'email': 'another@example.com',
            'password': 'password123',
            'confirm_password': 'password123',
            # Username is missing
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This field is required.', response.data)

    def test_login_failure_wrong_username(self):
        response = self.client.post('/auth/login', data={
            'username': 'wronguser',
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on login page
        self.assertIn(b'Login Unsuccessful. Please check username and password.', response.data)
        self.assertNotIn(b'Logout', response.data) # Ensure not logged in

    def test_login_failure_wrong_password(self):
        # First, register a user to attempt login with
        self.client.post('/auth/register', data={
            'first_name': 'Login',
            'last_name': 'Test',
            'username': 'logintestuser',
            'email': 'logintest@example.com',
            'password': 'correctpassword',
            'confirm_password': 'correctpassword'
        }, follow_redirects=True)

        # Attempt login with wrong password
        response = self.client.post('/auth/login', data={
            'username': 'logintestuser',
            'password': 'wrongpassword'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200) # Stays on login page
        self.assertIn(b'Login Unsuccessful. Please check username and password.', response.data)
        self.assertNotIn(b'Logout', response.data)

    def test_logout(self):
        # Register and login a user first
        self.client.post('/auth/register', data={
            'first_name': 'Logout',
            'last_name': 'Test',
            'username': 'logoutuser',
            'email': 'logout@example.com',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)

        self.client.post('/auth/login', data={
            'username': 'logoutuser',
            'password': 'password123'
        }, follow_redirects=True)

        # Test logout
        response_logout = self.client.get('/auth/logout', follow_redirects=True)
        self.assertEqual(response_logout.status_code, 200) # Should redirect to login page
        self.assertIn(b'You have been logged out.', response_logout.data)
        self.assertIn(b'Login', response_logout.data) # Should show login form again
        self.assertNotIn(b'Logout', response_logout.data) # Logout link should be gone


if __name__ == '__main__':
    unittest.main()
