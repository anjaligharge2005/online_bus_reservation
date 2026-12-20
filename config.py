
import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from .env
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:

    # =====================================
    # FLASK SECURITY
    # =====================================
    SECRET_KEY = os.getenv("SECRET_KEY")

    # =====================================
    # MYSQL DATABASE
    # =====================================
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
    MYSQL_DATABASE = os.getenv(
        "MYSQL_DATABASE",
        "online_bus_reservation"
    )

    # =====================================
    # ACADEMIC PROJECT RULE
    # =====================================
    PROFIT_PERCENT = 5

    # =====================================
    # EMAIL CONFIGURATION
    # =====================================
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", "587"))

    MAIL_USE_TLS = (
        os.getenv("MAIL_USE_TLS", "True").lower() == "true"
    )

    MAIL_USE_SSL = (
        os.getenv("MAIL_USE_SSL", "False").lower() == "true"
    )

    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")

    MAIL_DEFAULT_SENDER = os.getenv(
        "MAIL_DEFAULT_SENDER",
        os.getenv("MAIL_USERNAME")
    )

    # =====================================
    # PROJECT PARTNER EMAILS
    # Each partner receives a separate email
    # =====================================
    PROJECT_PARTNER_EMAILS = [
        email.strip()
        for email in os.getenv(
            "PROJECT_PARTNER_EMAILS", "anjaligharge2005@gmail.com,ghargesakshi77@gmail.com,sanketrjbhosale5555@gmail.com"
        ).split(",")
        if email.strip()
    ]
