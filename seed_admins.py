
import os
from werkzeug.security import generate_password_hash
from database.db import get_db_connection


ADMINS = [
    {
        "email": os.getenv("ADMIN_1_EMAIL"),
        "password": os.getenv("ADMIN_1_PASSWORD")
    },
    {
        "email": os.getenv("ADMIN_2_EMAIL"),
        "password": os.getenv("ADMIN_2_PASSWORD")
    },
    {
        "email": os.getenv("ADMIN_3_EMAIL"),
        "password": os.getenv("ADMIN_3_PASSWORD")
    }
]


def seed_admins():
    for admin in ADMINS:
        if not admin["email"] or not admin["password"]:
            raise ValueError("Admin email or password missing in .env")

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        for admin in ADMINS:
            password_hash = generate_password_hash(admin["password"])

            cursor.execute(
                """
                INSERT INTO admins
                (email, password_hash, is_active)
                VALUES (%s, %s, TRUE)
                ON DUPLICATE KEY UPDATE
                    password_hash = VALUES(password_hash),
                    is_active = TRUE
                """,
                (admin["email"], password_hash)
            )

        conn.commit()
        print("3 ADMIN ACCOUNTS CREATED SUCCESSFULLY")

    except Exception as e:
        conn.rollback()
        print("ERROR:", e)

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    seed_admins()
