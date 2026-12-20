import unittest
from unittest.mock import patch

from app import app


class HomeRouteTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_home_handles_database_connection_failure(self):
        with patch("app.get_db_connection", side_effect=RuntimeError("database unavailable")):
            response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"luxury", response.data.lower())


if __name__ == "__main__":
    unittest.main()