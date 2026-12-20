import unittest

from app import app


class AuthenticationRouteTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        self.client = app.test_client()

    def test_login_requires_email_and_password(self):
        response = self.client.post("/auth/login", data={})

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Email and password are required.", response.data)


if __name__ == "__main__":
    unittest.main()