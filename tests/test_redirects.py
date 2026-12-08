import unittest

from flask import url_for
from werkzeug.security import generate_password_hash

from config import TestingConfig
from pakmo import create_app, db
from pakmo.models import Person, User
from pakmo.utils.redirects import local_redirect_target


class LocalRedirectTargetTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)

    def target(self, value):
        with self.app.test_request_context("/", base_url="http://localhost"):
            return local_redirect_target(value)

    def test_paths_on_this_site_are_kept(self):
        self.assertEqual(self.target("/dashboard"), "/dashboard")
        self.assertEqual(self.target("/admin/users?page=2"), "/admin/users?page=2")
        self.assertEqual(self.target("http://localhost/dashboard?x=1#top"), "/dashboard?x=1")
        self.assertEqual(self.target("https://localhost"), "/")

    def test_other_hosts_and_schemes_are_refused(self):
        for value in (
            "https://example.org/",
            "//example.org/path",
            "/\\example.org",
            "////example.org",
            "/\t/example.org",
            " //example.org",
            "javascript:alert(1)",
            "http:example.org",
            "dashboard",
            "",
            None,
        ):
            with self.subTest(value=value):
                self.assertIsNone(self.target(value))


class LoginNextTestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app(TestingConfig)
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()
        self.client = self.app.test_client()
        person = Person(first_name="Next", last_name="Test", email="next@example.com")
        db.session.add(person)
        db.session.flush()
        db.session.add(User(username="nextuser", password_hash=generate_password_hash("password123"),
                            person_id=person.id))
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def login(self, next_value):
        return self.client.post("/auth/login", query_string={"next": next_value},
                                data={"username": "nextuser", "password": "password123"})

    def test_login_follows_a_local_next(self):
        response = self.login("/dashboard/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/dashboard/")

    def test_login_ignores_a_next_on_another_host(self):
        response = self.login("https://example.org/")
        with self.app.test_request_context():
            home = url_for("main.index")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], home)


if __name__ == "__main__":
    unittest.main()
