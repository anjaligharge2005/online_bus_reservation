import unittest
from unittest.mock import patch

from flask import Flask

from services.partner_email import send_partner_notifications


class PartnerEmailTests(unittest.TestCase):
    def test_no_partner_addresses_is_a_noop(self):
        app = Flask(__name__)
        app.config["PROJECT_PARTNER_EMAILS"] = []

        with app.app_context():
            with patch("services.partner_email.mail.send") as send:
                send_partner_notifications("Subject", "Body")
                send.assert_not_called()


if __name__ == "__main__":
    unittest.main()