
from flask import current_app
from flask_mail import Message

from extensions import mail


def send_partner_notifications(subject, body):

    partner_emails = current_app.config.get(
        "PROJECT_PARTNER_EMAILS", []
    )

    if not partner_emails:
        current_app.logger.warning(
            "No project partner email addresses configured."
        )
        return

    # Send an individual email to each partner
    for partner_email in partner_emails:

        try:
            message = Message(
                subject=subject,
                recipients=[partner_email],
                body=body
            )

            mail.send(message)

            current_app.logger.info(
                "Partner email sent to %s",
                partner_email
            )

        except Exception:
            current_app.logger.exception(
                "Failed to send partner email to %s",
                partner_email
            )
