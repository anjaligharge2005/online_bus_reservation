from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    current_app
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database.db import get_db_connection
from extensions import mail

import re
import traceback
from itsdangerous import (
    URLSafeTimedSerializer,
    SignatureExpired,
    BadSignature
)

from flask_mail import Message


auth_bp = Blueprint("auth", __name__)
# ============================================================
# LOGIN
# ============================================================

@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("login.html")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:

            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash
                FROM users
                WHERE email=%s
                LIMIT 1
                """,
                (email,)
            )

            user = cursor.fetchone()

            if not user or not check_password_hash(
                user["password_hash"],
                password
            ):
                flash("Invalid email or password.", "error")
                return render_template("login.html")

            session.clear()

            session["user_id"] = user["user_id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]

            flash("Login successful.", "success")

            return redirect(url_for("user.dashboard"))

        finally:

            cursor.close()
            conn.close()

    return render_template("login.html")


# ============================================================
# REGISTER
# ============================================================

@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        # ----------------------------------------------------
        # GET FORM DATA
        # ----------------------------------------------------

        full_name = request.form.get(
            "full_name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )


        # ----------------------------------------------------
        # 1. REQUIRED FIELD VALIDATION
        # ----------------------------------------------------

        if not all([
            full_name,
            email,
            phone,
            password,
            confirm_password
        ]):

            flash(
                "All fields are required.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 2. FULL NAME VALIDATION
        # ----------------------------------------------------

        name_pattern = r"^[A-Za-z ]{3,100}$"

        if not re.fullmatch(
            name_pattern,
            full_name
        ):

            flash(
                "Full name must contain only letters and spaces and must be at least 3 characters.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 3. GMAIL VALIDATION
        # ----------------------------------------------------

        gmail_pattern = (
            r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
        )

        if not re.fullmatch(
            gmail_pattern,
            email
        ):

            flash(
                "Please enter a valid Gmail address ending with @gmail.com.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 4. INDIAN MOBILE NUMBER VALIDATION
        # ----------------------------------------------------

        phone_pattern = r"^[789][0-9]{9}$"

        if not re.fullmatch(
            phone_pattern,
            phone
        ):

            flash(
                "Mobile number must contain exactly 10 digits and start with 7, 8, or 9.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 5. PASSWORD LENGTH
        # ----------------------------------------------------

        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 6. PASSWORD UPPERCASE
        # ----------------------------------------------------

        if not re.search(
            r"[A-Z]",
            password
        ):

            flash(
                "Password must contain at least one uppercase letter (A-Z).",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 7. PASSWORD LOWERCASE
        # ----------------------------------------------------

        if not re.search(
            r"[a-z]",
            password
        ):

            flash(
                "Password must contain at least one lowercase letter (a-z).",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 8. PASSWORD NUMBER
        # ----------------------------------------------------

        if not re.search(
            r"[0-9]",
            password
        ):

            flash(
                "Password must contain at least one number (0-9).",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 9. PASSWORD SPECIAL CHARACTER
        # ----------------------------------------------------

        if not re.search(
            r"[^A-Za-z0-9]",
            password
        ):

            flash(
                "Password must contain at least one special character such as @, #, $, or !.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # 10. CONFIRM PASSWORD
        # ----------------------------------------------------

        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "error"
            )

            return render_template(
                "register.html"
            )


        # ----------------------------------------------------
        # DATABASE CONNECTION
        # ----------------------------------------------------

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:

            # ------------------------------------------------
            # 11. DUPLICATE EMAIL CHECK
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE email=%s
                LIMIT 1
                """,
                (email,)
            )

            existing_email = cursor.fetchone()

            if existing_email:

                flash(
                    "This email is already registered. Please use another Gmail address.",
                    "error"
                )

                return render_template(
                    "register.html"
                )


            # ------------------------------------------------
            # 12. DUPLICATE MOBILE CHECK
            # ------------------------------------------------

            cursor.execute(
                """
                SELECT user_id
                FROM users
                WHERE phone=%s
                LIMIT 1
                """,
                (phone,)
            )

            existing_phone = cursor.fetchone()

            if existing_phone:

                flash(
                    "This mobile number is already registered. Please use another number.",
                    "error"
                )

                return render_template(
                    "register.html"
                )


            # ------------------------------------------------
            # 13. HASH PASSWORD
            # ------------------------------------------------

            password_hash = generate_password_hash(
                password
            )


            # ------------------------------------------------
            # 14. INSERT USER
            # ------------------------------------------------

            cursor.execute(
                """
                INSERT INTO users
                (
                    full_name,
                    email,
                    phone,
                    password_hash
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    full_name,
                    email,
                    phone,
                    password_hash
                )
            )


            # ------------------------------------------------
            # 15. SAVE TO DATABASE
            # ------------------------------------------------

            conn.commit()


            # ------------------------------------------------
            # 16. SUCCESS MESSAGE
            # ------------------------------------------------

            flash(
                "Registration successful. Please login.",
                "success"
            )

            return redirect(
                url_for("auth.login")
            )


        except Exception:

            conn.rollback()

            raise


        finally:

            cursor.close()
            conn.close()


    return render_template(
        "register.html"
    )


# ============================================================
# LOGOUT
# ============================================================

@auth_bp.get("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("index")
    )

# ============================================================
# FORGOT PASSWORD
# ============================================================


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        if not email:
            flash(
                "Please enter your registered Gmail address.",
                "error"
            )
            return redirect(url_for("auth.forgot_password"))

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT user_id, email
                FROM users
                WHERE email = %s
                LIMIT 1
            """, (email,))

            user = cursor.fetchone()

            if not user:
                flash(
                    "No account found with this Gmail address.",
                    "error"
                )
                return redirect(url_for("auth.forgot_password"))

            serializer = URLSafeTimedSerializer(
                current_app.config["SECRET_KEY"]
            )

            token = serializer.dumps(
                user["email"],
                salt="password-reset-salt"
            )

            reset_link = url_for(
                "auth.reset_password",
                token=token,
                _external=True
            )

            print("================================")
            print("PASSWORD RESET LINK")
            print(reset_link)
            print("================================")

            # --------------------------------------------
            # EMAIL SENDING IS OPTIONAL
            # --------------------------------------------
            try:
                msg = Message(
                    subject="Reset Your BusReserve Password",
                    recipients=[user["email"]],
                    body=f"""Hello,

Click the link below to reset your BusReserve password:

{reset_link}

This link will expire after 1 hour.

If you did not request a password reset, please ignore this email.

Thank you,
BusReserve Team
"""
                )

                mail.send(msg)

                print("PASSWORD RESET EMAIL SENT TO:", user["email"])

            except Exception as email_error:
                print("EMAIL SENDING FAILED:")
                traceback.print_exc()
                print("RESET LINK:", reset_link)

            flash(
                "Please set a new password for your account.",
                "success"
            )

            return redirect(
                url_for(
                    "auth.reset_password",
                    token=token
                )
            )

        except Exception as e:
            print("FORGOT PASSWORD ERROR:")
            traceback.print_exc()

            flash(
                "Something went wrong. Please try again.",
                "error"
            )

            return redirect(url_for("auth.forgot_password"))

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template("forgot_password.html")

# ============================================================
# RESET PASSWORD
# ============================================================


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    try:
        serializer = URLSafeTimedSerializer(
            current_app.config["SECRET_KEY"]
        )

        email = serializer.loads(
            token,
            salt="password-reset-salt",
            max_age=3600
        )

    except SignatureExpired:
        flash("Password reset link has expired.", "error")
        return redirect(url_for("auth.forgot_password"))

    except BadSignature:
        flash("Invalid password reset link.", "error")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":

        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        if len(password) < 6:
            flash(
                "Password must contain at least 6 characters.",
                "error"
            )
            return redirect(
                url_for(
                    "auth.reset_password",
                    token=token
                )
            )

        if password != confirm_password:
            flash(
                "Passwords do not match.",
                "error"
            )
            return redirect(
                url_for(
                    "auth.reset_password",
                    token=token
                )
            )

        conn = None
        cursor = None

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            password_hash = generate_password_hash(password)

            cursor.execute("""
                UPDATE users
                SET password_hash = %s
                WHERE email = %s
            """, (password_hash, email))

            conn.commit()

            flash(
                "Password reset successfully. Please login with your new password.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except Exception as e:
            if conn:
                conn.rollback()

            print("RESET PASSWORD ERROR:", e)

            flash(
                "Password could not be reset. Please try again.",
                "error"
            )

            return redirect(
                url_for(
                    "auth.reset_password",
                    token=token
                )
            )

        finally:
            if cursor:
                cursor.close()

            if conn:
                conn.close()

    return render_template(
        "reset_password.html",
        token=token
    )