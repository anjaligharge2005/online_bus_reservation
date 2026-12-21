
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database.db import get_db_connection

user_bp = Blueprint("user", __name__)


# ============================================================
# USER LOGIN CHECK
# ============================================================

def require_login():

    if "user_id" not in session:
        flash("Please login to access your dashboard.", "error")
        return False

    return True


# ============================================================
# USER DASHBOARD
# ============================================================

@user_bp.route("/dashboard")

def dashboard():

    if not require_login():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # USER INFORMATION
        cursor.execute(
            """
            SELECT
                user_id,
                full_name,
                email,
                phone,
                created_at
            FROM users
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash("User account was not found.", "error")
            return redirect(url_for("auth.login"))

        # TOTAL BOOKINGS
        cursor.execute(
            """
            SELECT COUNT(*) AS total_bookings
            FROM bookings
            WHERE user_id = %s
            """,
            (user_id,)
        )

        total_bookings = cursor.fetchone()["total_bookings"]

        # ACTIVE BOOKINGS
        cursor.execute(
            """
            SELECT COUNT(*) AS active_bookings
            FROM bookings
            WHERE user_id = %s
            AND status = 'CONFIRMED'
            """,
            (user_id,)
        )

        active_bookings = cursor.fetchone()["active_bookings"]

        # CANCELLED BOOKINGS
        cursor.execute(
            """
            SELECT COUNT(*) AS cancelled_bookings
            FROM bookings
            WHERE user_id = %s
            AND status = 'CANCELLED'
            """,
            (user_id,)
        )

        cancelled_bookings = cursor.fetchone()["cancelled_bookings"]

        # RECENT BOOKINGS - ONLY 5
        cursor.execute(
            """
            SELECT
                b.booking_id,
                b.pnr,
                b.total_amount,
                UPPER(b.status) AS status,
                b.booked_at,

                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.status AS schedule_status,

                r.source,
                r.destination,

                bu.bus_name,
                bu.bus_number

            FROM bookings b

            JOIN schedules s
                ON b.schedule_id = s.schedule_id

            JOIN routes r
                ON s.route_id = r.route_id

            JOIN buses bu
                ON s.bus_id = bu.bus_id

            WHERE b.user_id = %s

            ORDER BY b.booked_at DESC

            LIMIT 5
            """,
            (user_id,)
        )

        recent_bookings = cursor.fetchall()

        # COMPLETE BOOKING HISTORY FOR ANALYTICS
        cursor.execute(
            """
            SELECT
                CONCAT(r.source, ' → ', r.destination) AS route,

                DATE_FORMAT(
                    s.travel_date,
                    '%Y-%m-%d'
                ) AS travelDate,

                CAST(b.total_amount AS DOUBLE) AS amount,

                UPPER(b.status) AS status

            FROM bookings b

            JOIN schedules s
                ON b.schedule_id = s.schedule_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE b.user_id = %s

            ORDER BY s.travel_date ASC
            """,
            (user_id,)
        )

        analytics_bookings = cursor.fetchall()

        return render_template(
            "dashboard.html",
            user=user,
            total_bookings=total_bookings,
            active_bookings=active_bookings,
            cancelled_bookings=cancelled_bookings,
            recent_bookings=recent_bookings,
            analytics_bookings=analytics_bookings
        )

    finally:
        cursor.close()
        conn.close()


# ============================================================
# USER PROFILE
# ============================================================

@user_bp.route("/profile", methods=["GET", "POST"])
def profile():

    if not require_login():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # UPDATE USER PROFILE
        # ----------------------------------------------------

        if request.method == "POST":

            full_name = request.form.get("full_name", "").strip()
            phone = request.form.get("phone", "").strip()

            if not full_name or not phone:

                flash("Name and phone are required.", "error")

            else:

                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = %s,
                        phone = %s
                    WHERE user_id = %s
                    """,
                    (full_name, phone, user_id)
                )

                conn.commit()

                session["user_name"] = full_name

                flash("Profile updated.", "success")


        # ----------------------------------------------------
        # GET USER PROFILE
        # ----------------------------------------------------

        cursor.execute(
            """
            SELECT
                user_id,
                full_name,
                email,
                phone,
                created_at
            FROM users
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:

            session.clear()
            flash("User account was not found.", "error")

            return redirect(url_for("auth.login"))


        return render_template(
            "profile.html",
            user=user
        )

    finally:
        cursor.close()
        conn.close()
