import unittest
from flask import url_for
from pakmo import create_app, db
from pakmo.models import User, Person, Role, UserRole, Permission, RolePermission, SiteSetting
from pakmo.utils.app_status import is_initial_admin_setup_complete, mark_initial_admin_setup_complete, mark_initial_admin_setup_incomplete, INITIAL_ADMIN_SETUP_COMPLETE_KEY
from config import TestingConfig
from flask_login import current_user

class SetupTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()
        # Ensure setup is marked as incomplete before each test by default
        mark_initial_admin_setup_incomplete()
        # Verify it's actually incomplete by checking/setting the DB record directly
        # This ensures a clean state for each test regarding setup completion.
        setting = SiteSetting.query.filter_by(key=INITIAL_ADMIN_SETUP_COMPLETE_KEY).first()
        if setting:
            if setting.value == "true":
                setting.value = "false"
                db.session.add(setting)
                db.session.commit()
        else:
            # If it doesn't exist, is_initial_admin_setup_complete will correctly return False
            pass


    def tearDown(self):
        # It's good practice to ensure the user is logged out if a test logs someone in
        with self.client: # Use client as a context manager for session handling
             self.client.get(url_for('auth.logout')) # Assuming '/auth/logout' is the logout route

        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    # --- Test Redirection Logic ---
    def test_redirect_to_setup_if_not_complete(self):
        self.assertFalse(is_initial_admin_setup_complete(), "Pre-condition: Setup should be incomplete.")
        response = self.client.get(url_for('main.index'), follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(url_for('setup.create_admin') in response.location)

    def test_no_redirect_for_setup_page_if_not_complete(self):
        self.assertFalse(is_initial_admin_setup_complete(), "Pre-condition: Setup should be incomplete.")
        response = self.client.get(url_for('setup.create_admin'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Initial Admin Setup', response.data)

    def test_no_redirect_for_static_files_if_not_complete(self):
        self.assertFalse(is_initial_admin_setup_complete(), "Pre-condition: Setup should be incomplete.")
        # This test assumes 'pakmo/static/css/custom.css' exists or the static handler is robust.
        # If the file doesn't exist, it would be a 404, not a 302 to setup.
        response = self.client.get('/static/css/custom.css')
        self.assertNotEqual(response.status_code, 302)
        if response.location: # If there's a redirect for some other reason
            self.assertFalse(url_for('setup.create_admin') in response.location)


    def test_redirect_from_setup_if_already_complete(self):
        mark_initial_admin_setup_complete()
        self.assertTrue(is_initial_admin_setup_complete(), "Pre-condition: Setup should be complete.")
        response = self.client.get(url_for('setup.create_admin'), follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(url_for('main.index') in response.location)

        response_followed = self.client.get(url_for('setup.create_admin'), follow_redirects=True)
        self.assertIn(b'Initial setup has already been completed.', response_followed.data)

    # --- Test Form Validation ---
    def test_setup_form_empty_submission(self):
        self.assertFalse(is_initial_admin_setup_complete())
        response = self.client.post(url_for('setup.create_admin'), data={}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'This field is required.', response.data)
        self.assertIn(b'Initial Admin Setup', response.data)

    def test_setup_form_password_mismatch(self):
        self.assertFalse(is_initial_admin_setup_complete())
        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'testadmin', 'email': 'admin@example.com',
            'password': 'password123', 'confirm_password': 'password456'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Passwords must match.', response.data)

    def test_setup_form_invalid_email(self):
        self.assertFalse(is_initial_admin_setup_complete())
        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'testadmin', 'email': 'not-an-email',
            'password': 'password123', 'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Invalid email address.', response.data)

    def test_setup_form_username_too_short(self):
        self.assertFalse(is_initial_admin_setup_complete())
        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'adm', 'email': 'admin@example.com',
            'password': 'password123', 'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Username must be between 4 and 100 characters.', response.data)

    def test_setup_form_password_too_short(self):
        self.assertFalse(is_initial_admin_setup_complete())
        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'testadmin', 'email': 'admin@example.com',
            'password': 'pass', 'confirm_password': 'pass'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Password must be at least 8 characters long.', response.data)

    # --- Test Successful Setup ---
    def test_successful_admin_setup(self):
        self.assertFalse(is_initial_admin_setup_complete(), "Pre-setup: Initial setup should be marked as incomplete.")

        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'newadmin', 'email': 'newadmin@example.com',
            'password': 'StrongPassword123!', 'confirm_password': 'StrongPassword123!'
        }, follow_redirects=True)

        self.assertEqual(response.status_code, 200, f"Response data: {response.data.decode()}")
        self.assertIn(b'Admin account created successfully. You are now logged in.', response.data)
        self.assertIn(b'Logout', response.data) # Check for logout link as indication of login

        # Verify database state
        user = User.query.filter_by(username='newadmin').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.person.email, 'newadmin@example.com')

        admin_role = Role.query.filter_by(name='SystemAdmin', school_id=None).first()
        self.assertIsNotNone(admin_role, "SystemAdmin role was not created.")

        user_has_admin_role = UserRole.query.filter_by(user_id=user.id, role_id=admin_role.id).first()
        self.assertIsNotNone(user_has_admin_role, "Admin user was not assigned SystemAdmin role.")

        # Verify a core permission exists and is assigned to the SystemAdmin role
        perm_system_admin = Permission.query.filter_by(name='system:admin').first()
        self.assertIsNotNone(perm_system_admin, "'system:admin' permission was not created.")
        role_has_permission = RolePermission.query.filter_by(role_id=admin_role.id, permission_id=perm_system_admin.id).first()
        self.assertIsNotNone(role_has_permission, "SystemAdmin role does not have 'system:admin' permission.")

        self.assertTrue(is_initial_admin_setup_complete(), "Post-setup: Initial setup was not marked as complete.")

        # Verify user is logged in by checking current_user (requires request context)
        # An alternative to checking session directly is to make another request to a protected page.
        # For now, checking for 'Logout' in response and successful User object creation is a strong indicator.
        # To check current_user directly after the POST, you'd typically do it inside a `with self.client:` block
        # that encompasses the POST and subsequent GET if you want to check the state *within* the same "session context"
        # or rely on flask_login's current_user proxy behavior in tests.

        # Let's try accessing a protected route (e.g. main.index, if it shows user-specific info or requires login)
        # Since we followed redirects, `response` is already from `main.index`.
        # The check `self.assertIn(b'Logout', response.data)` already suggests this.

    def test_setup_username_already_taken_validation(self):
        self.assertFalse(is_initial_admin_setup_complete())
        existing_person = Person(first_name="Existing", last_name="User", email="existing@example.com")
        db.session.add(existing_person)
        db.session.flush()
        existing_user = User(username="existingadmin", password_hash="somehash", person_id=existing_person.id)
        db.session.add(existing_user)
        db.session.commit()

        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'existingadmin', 'email': 'newemail@example.com',
            'password': 'password123', 'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'That username is already taken.', response.data)
        self.assertFalse(is_initial_admin_setup_complete())

    def test_setup_email_already_taken_validation(self):
        self.assertFalse(is_initial_admin_setup_complete())
        existing_person = Person(first_name="Existing", last_name="Person", email="existingemail@example.com")
        db.session.add(existing_person)
        db.session.commit()

        response = self.client.post(url_for('setup.create_admin'), data={
            'username': 'newusername', 'email': 'existingemail@example.com',
            'password': 'password123', 'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'That email address is already registered.', response.data)
        self.assertFalse(is_initial_admin_setup_complete())

if __name__ == '__main__':
    unittest.main()
