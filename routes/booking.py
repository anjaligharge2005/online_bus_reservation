import os
from datetime import datetime, timedelta, time
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from database.db import get_db_connection
from flask_mail import Message
from extensions import mail
from services.partner_email import send_partner_notifications
booking_bp = Blueprint("booking", __name__)
def login_required():
    if "user_id" not in session:
        flash("Please login to continue.", "error")
        return False
    return True
# ============================================================
# BUS SEARCH PAGE
# ============================================================
@booking_bp.route("/search", methods=["GET", "POST"])
def search():
    if not login_required():
        return redirect(url_for("auth.login"))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        # =====================================================
        # LOAD ACTIVE ROUTES FOR DROPDOWN
        # =====================================================
        cursor.execute("""
            SELECT source, destination
            FROM routes
            WHERE status = 'ACTIVE'
            ORDER BY source, destination
        """)
        routes = cursor.fetchall()
        # Create unique city list
        cities = set()
        for route in routes:
            if route["source"]:
                cities.add(route["source"].strip())

            if route["destination"]:
                cities.add(route["destination"].strip())

        cities = sorted(cities)


        # =====================================================
        # SEARCH VALUES
        # =====================================================

        source = ""
        destination = ""
        travel_date = ""
        buses = []
        searched = False


        if request.method == "POST":

            source = request.form.get("source", "").strip()
            destination = request.form.get("destination", "").strip()
            travel_date = request.form.get("travel_date", "").strip()

            searched = True


            # =================================================
            # VALIDATION
            # =================================================

            if not source or not destination or not travel_date:

                flash(
                    "Please select source, destination and travel date.",
                    "error"
                )

                return render_template(
                    "search.html",
                    source=source,
                    destination=destination,
                    travel_date=travel_date,
                    buses=buses,
                    searched=searched,
                    cities=cities
                )


            if source.lower() == destination.lower():

                flash(
                    "Source and destination cannot be the same.",
                    "error"
                )

                return render_template(
                    "search.html",
                    source=source,
                    destination=destination,
                    travel_date=travel_date,
                    buses=buses,
                    searched=searched,
                    cities=cities
                )


            # =================================================
            # BUS SEARCH
            # =================================================

            cursor.execute("""
                SELECT
                    s.schedule_id,
                    s.travel_date,
                    s.departure_time,
                    s.arrival_time,
                    s.fare,

                    b.bus_id,
                    b.bus_name,
                    b.bus_number,
                    b.bus_type,
                    b.total_seats,

                    r.route_id,
                    r.source,
                    r.destination,

                    (
                        b.total_seats -
                        (
                            SELECT COUNT(*)
                            FROM seats st
                            WHERE st.schedule_id = s.schedule_id
                            AND st.status = 'BOOKED'
                        )
                    ) AS available_seats

                FROM schedules s

                INNER JOIN buses b
                    ON s.bus_id = b.bus_id

                INNER JOIN routes r
                    ON s.route_id = r.route_id

                WHERE
                    s.status = 'ACTIVE'
                    AND b.status = 'ACTIVE'
                    AND r.status = 'ACTIVE'

                    AND LOWER(r.source) = LOWER(%s)
                    AND LOWER(r.destination) = LOWER(%s)

                    AND s.travel_date = %s

                ORDER BY s.departure_time ASC
            """, (
                source,
                destination,
                travel_date
            ))

            buses = cursor.fetchall()


        return render_template(
            "search.html",
            source=source,
            destination=destination,
            travel_date=travel_date,
            buses=buses,
            searched=searched,
            cities=cities
        )


    except Exception as e:

        print("SEARCH ERROR:", repr(e))

        flash(
            "Unable to search buses.",
            "error"
        )

        return render_template(
            "search.html",
            source=source,
            destination=destination,
            travel_date=travel_date,
            buses=buses,
            searched=searched,
            cities=cities
        )


    finally:

        cursor.close()
        conn.close()

    return render_template(
        "search.html",
        buses=buses,
        searched=searched,
        source=source,
        destination=destination,
        travel_date=travel_date
    )


# ============================================================
# MY BOOKINGS
# ============================================================

@booking_bp.route("/my-bookings")
def my_bookings():

    if not login_required():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                b.booking_id,
                b.pnr,
                b.total_amount,
                b.status,
                b.booked_at,

                s.travel_date,
                s.departure_time,
                s.arrival_time,

                r.source,
                r.destination,

                bu.bus_name,
                bu.bus_number

            FROM bookings b

            INNER JOIN schedules s
                ON b.schedule_id = s.schedule_id

            INNER JOIN routes r
                ON s.route_id = r.route_id

            INNER JOIN buses bu
                ON s.bus_id = bu.bus_id

            WHERE b.user_id = %s
                AND b.status = 'CONFIRMED'
            ORDER BY b.booked_at DESC
            """,
            (user_id,)
        )

        bookings = cursor.fetchall()

        return render_template(
            "my_bookings.html",
            bookings=bookings
        )

    finally:

        cursor.close()
        conn.close()

@booking_bp.route("/seats/<int:schedule_id>")
def seat_selection(schedule_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status AS schedule_status,

                b.bus_id,
                b.bus_name,
                b.bus_number,
                b.bus_type,
                b.total_seats,
                b.status AS bus_status,

                r.route_id,
                r.source,
                r.destination,
                r.distance_km,
                r.status AS route_status

            FROM schedules s

            INNER JOIN buses b
                ON s.bus_id = b.bus_id

            INNER JOIN routes r
                ON s.route_id = r.route_id

            WHERE s.schedule_id = %s
              AND s.status = 'ACTIVE'
              AND b.status = 'ACTIVE'
              AND r.status = 'ACTIVE'

            LIMIT 1

        """, (schedule_id,))

        schedule = cursor.fetchone()

        if not schedule:

            flash(
                "This bus schedule is no longer available.",
                "error"
            )

            return redirect(
                url_for("booking.search")
            )


        # GET BOOKED SEATS

        cursor.execute("""
            SELECT seat_number
            FROM seats
            WHERE schedule_id = %s
              AND status = 'BOOKED'
        """, (schedule_id,))

        booked_rows = cursor.fetchall()


        booked_seats = [
            str(row["seat_number"])
            for row in booked_rows
        ]


        # GENERATE SEATS

        total_seats = int(
            schedule["total_seats"]
        )

        seats = []

        for seat_number in range(
            1,
            total_seats + 1
        ):

            status = (
                "BOOKED"
                if str(seat_number)
                in booked_seats
                else "AVAILABLE"
            )

            seats.append({
                "seat_number": seat_number,
                "status": status
            })


        return render_template(
            "booking/seat_selection.html",
            schedule=schedule,
            seats=seats,
            booked_seats=booked_seats
        )


    except Exception as e:

        print(
            "SEAT SELECTION ERROR:",
            repr(e)
        )

        flash(
            f"Unable to load seats: {e}",
            "error"
        )

        return redirect(
            url_for("booking.search")
        )


    finally:

        cursor.close()
        conn.close()
@booking_bp.route("/passenger-details", methods=["POST"])
def passenger_details():
    if not login_required():
        return redirect(url_for("auth.login"))

    schedule_id = request.form.get("schedule_id", "").strip()
    selected_seats = request.form.get("selected_seats", "").strip()

    if not schedule_id or not selected_seats:
        flash("Please select at least one seat.", "error")
        return redirect(url_for("booking.search"))

    seats = [
        seat.strip()
        for seat in selected_seats.split(",")
        if seat.strip()
    ]

    if not seats:
        flash("Please select at least one seat.", "error")
        return redirect(url_for("booking.search"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                b.bus_name,
                b.bus_number,
                r.source,
                r.destination
            FROM schedules s
            JOIN buses b ON s.bus_id = b.bus_id
            JOIN routes r ON s.route_id = r.route_id
            WHERE s.schedule_id = %s
            AND s.status = 'ACTIVE'
            AND b.status = 'ACTIVE'
            AND r.status = 'ACTIVE'
            LIMIT 1
        """, (schedule_id,))

        schedule = cursor.fetchone()

        if not schedule:
            flash("Bus schedule not found.", "error")
            return redirect(url_for("booking.search"))

        # Verify that selected seats belong to this schedule
        placeholders = ",".join(["%s"] * len(seats))

        cursor.execute(
            f"""
            SELECT seat_number, status
            FROM seats
            WHERE schedule_id = %s
            AND seat_number IN ({placeholders})
            """,
            [schedule_id] + seats
        )

        seat_rows = cursor.fetchall()

        print("DEBUG schedule_id:", schedule_id)
        print("DEBUG seats received:", seats)
        print("DEBUG seat_rows from DB:", seat_rows)

        if len(seat_rows) != len(seats):

            flash("One or more selected seats are invalid.", "error")

            return redirect(
                url_for(
                    "booking.seat_selection",
                    schedule_id=schedule_id
                )
            )

        for seat in seat_rows:
            if seat["status"] != "AVAILABLE":
                flash(
                    f"Seat {seat['seat_number']} is no longer available.",
                    "error"
                )
                return redirect(
                    url_for(
                        "booking.seat_selection",
                        schedule_id=schedule_id
                    )
                )

        return render_template(
            "passenger_details.html",
            schedule=schedule,
            selected_seats=seats
        )

    except Exception as e:
        print("PASSENGER DETAILS ERROR:", e)
        flash("Unable to load passenger details.", "error")
        return redirect(url_for("booking.search"))

    finally:
        cursor.close()
        conn.close()

# ============================================================
# BOOKING CONFIRMATION
# ============================================================

@booking_bp.route("/confirm-booking", methods=["POST"])
def confirm_booking():
    if not login_required():
        return redirect(url_for("auth.login"))

    schedule_id = request.form.get("schedule_id", "").strip()
    selected_seats = request.form.get("selected_seats", "").strip()

    if not schedule_id or not selected_seats:
        flash("Please select seats before continuing.", "error")
        return redirect(url_for("booking.search"))

    seats = [seat.strip() for seat in selected_seats.split(",") if seat.strip()]

    if not seats:
        flash("Please select at least one seat.", "error")
        return redirect(url_for("booking.seat_selection",
                                schedule_id=schedule_id))

    # Passenger information
    names = request.form.getlist("passenger_name")
    ages = request.form.getlist("passenger_age")
    genders = request.form.getlist("passenger_gender")
    phones = request.form.getlist("passenger_phone")

    if len(names) != len(seats):
        flash("Passenger details do not match selected seats.", "error")
        return redirect(url_for("booking.seat_selection",
                                schedule_id=schedule_id))

    if len(ages) != len(seats) or len(genders) != len(seats) or len(phones) != len(seats):
        flash("Please enter complete passenger details.", "error")
        return redirect(url_for("booking.seat_selection",
                                schedule_id=schedule_id))

    passengers = []

    for i, seat in enumerate(seats):

        name = names[i].strip()
        age = ages[i].strip()
        gender = genders[i].strip()
        phone = phones[i].strip()

        if not name or not age or not gender or not phone:
            flash(f"Please complete passenger details for seat {seat}.", "error")
            return redirect(url_for("booking.seat_selection",
                                    schedule_id=schedule_id))

        if not age.isdigit() or int(age) < 1 or int(age) > 100:
            flash(f"Invalid age for passenger on seat {seat}.", "error")
            return redirect(url_for("booking.seat_selection",
                                    schedule_id=schedule_id))

        if gender not in ["Male", "Female", "Other"]:
            flash(f"Invalid gender for seat {seat}.", "error")
            return redirect(url_for("booking.seat_selection",
                                    schedule_id=schedule_id))

        if not phone.isdigit() or len(phone) != 10:
            flash(f"Invalid phone number for seat {seat}.", "error")
            return redirect(url_for("booking.seat_selection",
                                    schedule_id=schedule_id))

        passengers.append({
            "seat": seat,
            "name": name,
            "age": int(age),
            "gender": gender,
            "phone": phone
        })

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Get schedule information
        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status,
                b.bus_name,
                b.bus_number,
                r.source,
                r.destination
            FROM schedules s
            JOIN buses b ON s.bus_id = b.bus_id
            JOIN routes r ON s.route_id = r.route_id
            WHERE s.schedule_id = %s
            LIMIT 1
        """, (schedule_id,))

        schedule = cursor.fetchone()

        if not schedule:
            flash("Bus schedule not found.", "error")
            return redirect(url_for("booking.search"))

        if schedule["status"] != "ACTIVE":
            flash("This bus schedule is not active.", "error")
            return redirect(url_for("booking.search"))

        # Check selected seats
        placeholders = ",".join(["%s"] * len(seats))

        cursor.execute(
            f"""
            SELECT seat_id, seat_number, status
            FROM seats
            WHERE schedule_id = %s
            AND seat_number IN ({placeholders})
            """,
            [schedule_id] + seats
        )

        seat_rows = cursor.fetchall()

        if len(seat_rows) != len(seats):
            flash("One or more selected seats are invalid.", "error")
            return redirect(url_for(
                "booking.seat_selection",
                schedule_id=schedule_id
            ))

        for seat_row in seat_rows:
            if seat_row["status"] != "AVAILABLE":
                flash(
                    f"Seat {seat_row['seat_number']} is no longer available.",
                    "error"
                )
                return redirect(url_for(
                    "booking.seat_selection",
                    schedule_id=schedule_id
                ))

        # Calculate total
        total_amount = float(schedule["fare"]) * len(seats)

        return render_template(
            "booking_confirmation.html",
            schedule=schedule,
            passengers=passengers,
            seat_rows=seat_rows,
            selected_seats=seats,
            total_amount=total_amount
        )

    except Exception as e:

        print("CONFIRM BOOKING ERROR:", e)

        flash(
            "Unable to prepare booking confirmation.",
            "error"
        )

        return redirect(url_for("booking.search"))

    finally:

        cursor.close()
        conn.close()


# ============================================================
# COMPLETE BOOKING + DEMO PAYMENT
# ============================================================

@booking_bp.route("/complete-booking", methods=["POST"])
def complete_booking():

    if not login_required():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    schedule_id = request.form.get("schedule_id", "").strip()
    selected_seats = request.form.get("selected_seats", "").strip()
    payment_method = request.form.get("payment_method", "").strip()

    # ==================================================
    # GET PENDING BOOKING
    # ==================================================

    pending = session.get("pending_booking", {})

    if not schedule_id:
        schedule_id = str(
            pending.get("schedule_id", "")
        )

    if not selected_seats:
        selected_seats = pending.get(
            "selected_seats",
            ""
        )

    # ==================================================
    # SELECTED SEATS
    # ==================================================

    seats = [
        seat.strip()
        for seat in selected_seats.split(",")
        if seat.strip()
    ]

    # ==================================================
    # PAYMENT METHOD
    # ==================================================

    if payment_method not in [
        "CARD",
        "UPI",
        "NET_BANKING",
        "CASH"
    ]:

        flash(
            "Please select a valid payment method.",
            "error"
        )

        return redirect(
            url_for("booking.payment_page")
        )

    print(
        "SIMULATED PAYMENT SUCCESS:",
        payment_method
    )

    # ==================================================
    # BASIC VALIDATION
    # ==================================================

    if not schedule_id or not seats:

        flash(
            "Invalid booking request.",
            "error"
        )

        return redirect(
            url_for("booking.search")
        )

    # ==================================================
    # PASSENGER INFORMATION
    # ==================================================

    passengers = pending.get(
        "passengers",
        []
    )

    if len(passengers) != len(seats):

        names = request.form.getlist(
            "passenger_name"
        )

        ages = request.form.getlist(
            "passenger_age"
        )

        genders = request.form.getlist(
            "passenger_gender"
        )

        phones = request.form.getlist(
            "passenger_phone"
        )

        if (
            len(names) == len(seats)
            and len(ages) == len(seats)
            and len(genders) == len(seats)
            and len(phones) == len(seats)
        ):

            passengers = []

            for i, seat in enumerate(seats):

                passengers.append({
                    "seat": seat,
                    "name": names[i].strip(),
                    "age": ages[i].strip(),
                    "gender": genders[i].strip(),
                    "phone": phones[i].strip()
                })

        else:

            flash(
                "Passenger information is incomplete.",
                "error"
            )

            session.pop(
                "pending_booking",
                None
            )

            return redirect(
                url_for("booking.search")
            )

    # ==================================================
    # DATABASE
    # ==================================================

    conn = get_db_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    try:

        conn.start_transaction()

        # ==================================================
        # GET SCHEDULE
        # ==================================================

        cursor.execute(
            """
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status,

                b.bus_name,
                b.bus_number,

                r.source,
                r.destination

            FROM schedules s

            JOIN buses b
                ON s.bus_id = b.bus_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE s.schedule_id = %s
            AND s.status = 'ACTIVE'
            AND b.status = 'ACTIVE'
            AND r.status = 'ACTIVE'
            FOR UPDATE
            """,
            (schedule_id,)
        )

        schedule = cursor.fetchone()

        if not schedule:

            raise Exception(
                "Schedule not found."
            )

        if schedule["status"] != "ACTIVE":

            raise Exception(
                "This schedule is not active."
            )

        # ==================================================
        # LOCK SELECTED SEATS
        # ==================================================

        placeholders = ",".join(
            ["%s"] * len(seats)
        )

        cursor.execute(
            f"""
            SELECT
                seat_id,
                seat_number,
                status

            FROM seats

            WHERE schedule_id = %s

            AND seat_number IN ({placeholders})

            FOR UPDATE
            """,
            [schedule_id] + seats
        )

        seat_rows = cursor.fetchall()

        if len(seat_rows) != len(seats):

            raise Exception(
                "One or more selected seats do not exist."
            )

        # ==================================================
        # CHECK SEAT AVAILABILITY
        # ==================================================

        for seat in seat_rows:

            if seat["status"] != "AVAILABLE":

                raise Exception(
                    f"Seat {seat['seat_number']} "
                    "has already been booked."
                )

        # ==================================================
        # SEAT MAP
        # ==================================================

        seat_map = {
            str(row["seat_number"]): row["seat_id"]
            for row in seat_rows
        }

        # ==================================================
        # PASSENGER VALIDATION
        # ==================================================

        if len(passengers) != len(seats):

            raise Exception(
                "Passenger information does not "
                "match selected seats."
            )

        for passenger in passengers:

            seat_number = str(
                passenger.get("seat", "")
            ).strip()

            name = str(
                passenger.get("name", "")
            ).strip()

            age = str(
                passenger.get("age", "")
            ).strip()

            gender = str(
                passenger.get("gender", "")
            ).strip()

            phone = str(
                passenger.get("phone", "")
            ).strip()

            if seat_number not in seat_map:

                raise Exception(
                    f"Invalid seat {seat_number}."
                )

            if (
                not name
                or not age
                or not gender
                or not phone
            ):

                raise Exception(
                    f"Passenger details missing "
                    f"for seat {seat_number}."
                )

            if (
                not age.isdigit()
                or int(age) < 1
                or int(age) > 100
            ):

                raise Exception(
                    f"Invalid age for seat "
                    f"{seat_number}."
                )

            if gender not in [
                "Male",
                "Female",
                "Other"
            ]:

                raise Exception(
                    f"Invalid gender for seat "
                    f"{seat_number}."
                )

            if (
                not phone.isdigit()
                or len(phone) != 10
            ):

                raise Exception(
                    f"Invalid phone number for "
                    f"seat {seat_number}."
                )

        # ==================================================
        # TOTAL AMOUNT
        # ==================================================

        total_amount = round(
            float(schedule["fare"])
            * len(seats),
            2
        )

        # ==================================================
        # ADMIN PROFIT 5%
        # ==================================================

        admin_profit = round(
            total_amount * 5 / 100,
            2
        )

        # ==================================================
        # GENERATE PNR
        # ==================================================

        import uuid

        pnr = (
            "PNR"
            + uuid.uuid4()
            .hex[:10]
            .upper()
        )

        # ==================================================
        # CREATE BOOKING
        # ==================================================

        cursor.execute(
            """
            INSERT INTO bookings
            (
                user_id,
                schedule_id,
                pnr,
                total_amount,
                admin_profit,
                status
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                'CONFIRMED'
            )
            """,
            (
                user_id,
                schedule_id,
                pnr,
                total_amount,
                admin_profit
            )
        )

        booking_id = cursor.lastrowid

        # ==================================================
        # INSERT PASSENGERS
        # ==================================================

        for passenger in passengers:

            seat_number = str(
                passenger["seat"]
            ).strip()

            cursor.execute(
                """
                INSERT INTO passengers
                (
                    booking_id,
                    seat_id,
                    name,
                    age,
                    gender,
                    phone
                )

                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    booking_id,
                    seat_map[seat_number],
                    passenger["name"],
                    int(passenger["age"]),
                    passenger["gender"],
                    passenger["phone"]
                )
            )

        # ==================================================
        # BOOK SEATS
        # ==================================================

        cursor.execute(
            f"""
            UPDATE seats

            SET status = 'BOOKED'

            WHERE schedule_id = %s

            AND seat_number IN ({placeholders})
            """,
            [schedule_id] + seats
        )

        # ==================================================
        # DEMO PAYMENT
        # ==================================================

        transaction_ref = (
            "TXN"
            + uuid.uuid4()
            .hex[:12]
            .upper()
        )

        cursor.execute(
            """
            INSERT INTO payments
            (
                booking_id,
                amount,
                payment_method,
                payment_status,
                transaction_ref
            )

            VALUES
            (
                %s,
                %s,
                %s,
                'SUCCESS',
                %s
            )
            """,
            (
                booking_id,
                total_amount,
                payment_method,
                transaction_ref
            )
        )
        # ==========================================
        # GET CUSTOMER EMAIL
        # ==========================================

        cursor.execute("""
            SELECT full_name, email
            FROM users
            WHERE user_id = %s
            LIMIT 1
        """, (user_id,))

        customer = cursor.fetchone()

        # ==================================================
        # COMMIT
        # ==================================================

        conn.commit()

        # Clear temporary booking session

        session.pop(
            "pending_booking",
            None
        )
        # ==========================================
        # SEND BOOKING CONFIRMATION EMAIL
        # ==========================================

        customer_name = (
            customer.get("full_name") or "Customer"
            if customer else "Customer"
        )

        customer_email = (
            customer.get("email")
            if customer else None
        )

        passenger_details = "\n".join(
            [
                f"- {p['name']} | Seat: {p['seat']} | "
                f"Age: {p['age']} | Gender: {p['gender']}"
                for p in passengers
            ]
        )

        email_body = f"""
Hello {customer_name},

Your bus booking has been confirmed successfully!

Booking ID: {booking_id}
PNR: {pnr}

Bus: {schedule['bus_name']}
Bus Number: {schedule['bus_number']}
From: {schedule['source']}
To: {schedule['destination']}

Travel Date: {schedule['travel_date']}
Departure: {schedule['departure_time']}
Arrival: {schedule['arrival_time']}

Seats: {', '.join(seats)}

Passengers:
{passenger_details}

Total Amount: Rs. {total_amount:.2f}
Payment Method: {payment_method}
Payment Status: SUCCESS

Thank you for booking with Online Bus Reservation System.

Regards,
Online Bus Reservation Team
"""

       
        # ==================================================
        # SEND CUSTOMER AND PARTNER EMAILS
        # ==================================================

        if os.getenv("EMAIL_NOTIFICATIONS_ENABLED", "false").lower() == "true":

            # Send email to customer
            if customer_email:
                try:
                    message = Message(
                        subject=f"Booking Confirmed - PNR {pnr}",
                        recipients=[customer_email],
                        body=email_body
                    )

                    mail.send(message)

                    current_app.logger.info(
                        "Customer booking email sent."
                    )

                except Exception:
                    current_app.logger.exception(
                        "Customer booking email failed."
                    )

            # Send notification emails to partners
            try:
                send_partner_notifications(
                    subject=f"New Bus Booking - PNR {pnr}",
                    body=f"""
A new booking has been confirmed.

Booking ID: {booking_id}
PNR: {pnr}
Customer: {customer_name}
Customer Email: {customer_email or 'Not available'}

Bus: {schedule['bus_name']}
Bus Number: {schedule['bus_number']}
Route: {schedule['source']} to {schedule['destination']}

Travel Date: {schedule['travel_date']}
Seats: {', '.join(seats)}
Total Amount: Rs. {total_amount:.2f}
Payment Method: {payment_method}
Payment Status: SUCCESS
"""
                )

            except Exception:
                current_app.logger.exception(
                    "Partner notification failed."
                )

        else:
            current_app.logger.info(
                "Email notifications disabled."
            )

        # ==================================================
        # BOOKING SUCCESS LOG
        # ==================================================

        print("================================")
        print("BOOKING SUCCESS")
        print("Booking ID:", booking_id)
        print("PNR:", pnr)
        print("Payment:", payment_method)
        print("================================")

        # ==================================================
        # GO TO BOOKING SUCCESS PAGE
        # ==================================================

        return redirect(
            url_for(
                "booking.booking_success",
                booking_id=booking_id
            )
        )

    except Exception as e:

        conn.rollback()

        print(
            "COMPLETE BOOKING ERROR:",
            repr(e)
        )

        flash(
            f"Booking failed: {str(e)}",
            "error"
        )

        return redirect(
            url_for(
                "booking.payment_page"
            )
        )

    finally:

        cursor.close()
        conn.close()


# ============================================================
# BOOKING SUCCESS
# ============================================================

@booking_bp.route("/booking-success/<int:booking_id>")
def booking_success(booking_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ==================================================
        # BOOKING + SCHEDULE + BUS + ROUTE
        # ==================================================

        cursor.execute("""
            SELECT
                bk.booking_id,
                bk.user_id,
                bk.schedule_id,
                bk.pnr,
                bk.total_amount,
                bk.admin_profit,
                bk.status,
                bk.booked_at,

                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,

                b.bus_name,
                b.bus_number,

                r.source,
                r.destination

            FROM bookings bk

            INNER JOIN schedules s
                ON bk.schedule_id = s.schedule_id

            INNER JOIN buses b
                ON s.bus_id = b.bus_id

            INNER JOIN routes r
                ON s.route_id = r.route_id

            WHERE bk.booking_id = %s
            AND bk.user_id = %s

            LIMIT 1
        """, (booking_id, user_id))

        booking = cursor.fetchone()

        if not booking:

            flash(
                "Booking not found.",
                "error"
            )

            return redirect(
                url_for("user.dashboard")
            )

        # ==================================================
        # PAYMENT
        # ==================================================

        cursor.execute("""
            SELECT
                payment_id,
                booking_id,
                amount,
                payment_method,
                payment_status,
                transaction_ref,
                paid_at

            FROM payments

            WHERE booking_id = %s

            ORDER BY payment_id DESC

            LIMIT 1
        """, (booking_id,))

        payment = cursor.fetchone()

        # ==================================================
        # PASSENGERS + SEAT NUMBER
        # ==================================================

        cursor.execute("""
            SELECT
                p.passenger_id,
                p.booking_id,
                p.name,
                p.age,
                p.gender,
                p.phone,
                s.seat_number

            FROM passengers p

            LEFT JOIN seats s
                ON p.seat_id = s.seat_id

            WHERE p.booking_id = %s

            ORDER BY
                CAST(s.seat_number AS UNSIGNED)
        """, (booking_id,))

        passengers = cursor.fetchall()

        # ==================================================
        # SEND EVERYTHING TO TEMPLATE
        # ==================================================

        return render_template(
            "booking_success.html",

            booking=booking,

            payment=payment,

            passengers=passengers,

            # These are explicitly supplied
            # for the PDF ticket template.
            schedule=booking

        )

    except Exception as e:

        print("BOOKING SUCCESS ERROR:", repr(e))

        flash(
            f"Booking details error: {str(e)}",
            "error"
        )

        return redirect(
            url_for("user.dashboard")
        )

    finally:

        cursor.close()
        conn.close()

# ============================================================
# VIEW TICKET
# ============================================================

@booking_bp.route("/ticket/<int:booking_id>")
def ticket(booking_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # BOOKING + JOURNEY DETAILS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                b.booking_id,
                b.user_id,
                b.pnr,
                b.total_amount,
                b.admin_profit,
                b.status,
                b.booked_at,

                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,

                bus.bus_name,
                bus.bus_number,
                bus.bus_type,

                r.source,
                r.destination

            FROM bookings b

            JOIN schedules s
                ON b.schedule_id = s.schedule_id

            JOIN buses bus
                ON s.bus_id = bus.bus_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE b.booking_id = %s
              AND b.user_id = %s

            LIMIT 1
        """, (
            booking_id,
            user_id
        ))

        booking = cursor.fetchone()

        if not booking:

            flash(
                "Ticket not found.",
                "error"
            )

            return redirect(
                url_for("booking.my_bookings")
            )

        # ----------------------------------------------------
        # PASSENGERS + SEATS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                p.passenger_id,
                p.name,
                p.age,
                p.gender,
                p.phone,
                s.seat_number

            FROM passengers p

            LEFT JOIN seats s
                ON p.seat_id = s.seat_id

            WHERE p.booking_id = %s

            ORDER BY
                CAST(s.seat_number AS UNSIGNED)
        """, (
            booking_id,
        ))

        passengers = cursor.fetchall()

        # ----------------------------------------------------
        # PAYMENT
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                payment_id,
                amount,
                payment_method,
                payment_status,
                transaction_ref,
                paid_at

            FROM payments

            WHERE booking_id = %s

            ORDER BY payment_id DESC

            LIMIT 1
        """, (
            booking_id,
        ))

        payment = cursor.fetchone()

        # ----------------------------------------------------
        # SHOW TICKET PAGE
        # ----------------------------------------------------

        return render_template(
            "ticket.html",
            booking=booking,
            passengers=passengers,
            payment=payment,
            schedule=booking
        )

    except Exception as e:

        print(
            "TICKET ERROR:",
            e
        )

        flash(
            "Unable to load ticket.",
            "error"
        )

        return redirect(
            url_for("booking.my_bookings")
        )

    finally:

        cursor.close()
        conn.close()
# ============================================================
# CANCEL BOOKING
# ============================================================


@booking_bp.route("/cancel/<int:booking_id>", methods=["GET", "POST"])
def cancel_booking(booking_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # -----------------------------------------------
        # FETCH BOOKING
        # -----------------------------------------------
        
        cursor.execute("""
            SELECT
                b.booking_id,
                b.user_id,
                b.schedule_id,
                b.pnr,
                b.total_amount,
                b.admin_profit,
                b.status AS booking_status,
                b.booked_at,

                u.full_name,
                u.email,

                s.travel_date,
                s.departure_time,
                s.fare,

                bus.bus_name,
                bus.bus_number,

                r.source,
                r.destination

            FROM bookings b

            JOIN users u
                ON b.user_id = u.user_id

            JOIN schedules s
                ON b.schedule_id = s.schedule_id

            JOIN buses bus
                ON s.bus_id = bus.bus_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE b.booking_id = %s
            AND b.user_id = %s

            LIMIT 1
        """, (booking_id, session["user_id"]))

        booking = cursor.fetchone()


        if not booking:
            flash("Booking not found.", "error")
            return redirect(url_for("booking.my_bookings"))

        if booking["booking_status"] == "CANCELLED":
            flash("This booking is already cancelled.", "warning")
            return redirect(url_for("booking.my_bookings"))

        if booking["booking_status"] != "CONFIRMED":
            flash("This booking cannot be cancelled.", "error")
            return redirect(url_for("booking.my_bookings"))

        # -----------------------------------------------
        # CALCULATE TRAVEL DATETIME
        # -----------------------------------------------
        now = datetime.now()

        travel_date = booking["travel_date"]
        departure_time = booking["departure_time"]

        if isinstance(travel_date, datetime):
            travel_date = travel_date.date()

        if isinstance(departure_time, timedelta):
            travel_datetime = (
                datetime.combine(
                    travel_date,
                    datetime.min.time()
                )
                + departure_time
            )

        elif isinstance(departure_time, time):
            travel_datetime = datetime.combine(
                travel_date,
                departure_time
            )

        elif isinstance(departure_time, str):
            departure_time = departure_time.strip()

            if "." in departure_time:
                departure_time = departure_time.split(".")[0]

            parsed_time = None

            for time_format in ["%H:%M:%S", "%H:%M"]:
                try:
                    parsed_time = datetime.strptime(
                        departure_time,
                        time_format
                    ).time()
                    break
                except ValueError:
                    continue

            if parsed_time is None:
                raise Exception(
                    f"Invalid departure time: {departure_time}"
                )

            travel_datetime = datetime.combine(
                travel_date,
                parsed_time
            )

        else:
            raise Exception(
                "Unsupported departure time type: "
                f"{type(departure_time)}"
            )

        hours_remaining = (
            travel_datetime - now
        ).total_seconds() / 3600

        # Debug: terminal me values dikhegi
        print("================================")
        print("BOOKING ID:", booking_id)
        print("NOW:", now)
        print("TRAVEL DATE:", travel_date)
        print("DEPARTURE TIME:", departure_time)
        print("TRAVEL DATETIME:", travel_datetime)
        print("HOURS REMAINING:", hours_remaining)
        print("================================")

        if hours_remaining <= 0:
            flash(
                "Cancellation is not allowed after the journey has started.",
                "error"
            )
            return redirect(url_for("booking.my_bookings"))

        # -----------------------------------------------
        # CANCELLATION CHARGES
        # Ye GET/POST dono ke liye zaroori hai
        # -----------------------------------------------
        if hours_remaining > 48:
            charge_percent = 10
            refund_percent = 90

        elif hours_remaining >= 24:
            charge_percent = 25
            refund_percent = 75

        elif hours_remaining >= 12:
            charge_percent = 50
            refund_percent = 50

        else:
            charge_percent = 75
            refund_percent = 25

        total_amount = float(booking["total_amount"])

        cancellation_charge = round(
            (total_amount * charge_percent) / 100,
            2
        )

        refund_amount = round(
            total_amount - cancellation_charge,
            2
        )

        # -----------------------------------------------
        # GET: SHOW CANCELLATION PAGE
        # -----------------------------------------------
        if request.method == "GET":

            return render_template(
                "cancellation.html",
                booking=booking,
                hours_remaining=round(hours_remaining, 2),
                charge_percent=charge_percent,
                refund_percent=refund_percent,
                cancellation_charge=cancellation_charge,
                refund_amount=refund_amount
            )

        # -----------------------------------------------
        # POST: CANCEL BOOKING
        # -----------------------------------------------
        cursor.execute("""
            UPDATE bookings
            SET status = 'CANCELLED'
            WHERE booking_id = %s
              AND user_id = %s
              AND status = 'CONFIRMED'
        """, (booking_id, session["user_id"]))

        if cursor.rowcount != 1:
            raise Exception("Booking could not be cancelled.")

        cursor.execute("""
            UPDATE seats se
            JOIN passengers p
                ON se.seat_id = p.seat_id
            SET se.status = 'AVAILABLE'
            WHERE p.booking_id = %s
        """, (booking_id,))

        cursor.execute("""
            UPDATE payments
            SET payment_status = 'REFUNDED'
            WHERE booking_id = %s
        """, (booking_id,))

        cursor.execute("""
            INSERT INTO cancellations
            (
                booking_id,
                cancellation_percent,
                cancellation_charge,
                refund_amount,
                cancelled_at
            )
            VALUES (%s, %s, %s, %s, NOW())
        """, (
            booking_id,
            charge_percent,
            cancellation_charge,
            refund_amount
        ))

        cursor.execute("""
            INSERT INTO refunds
            (
                booking_id,
                original_amount,
                admin_profit,
                cancellation_charge,
                refund_amount,
                status,
                refund_date
            )
            VALUES (%s, %s, %s, %s, %s, 'PROCESSED', NOW())
        """, (
            booking_id,
            total_amount,
            booking["admin_profit"],
            cancellation_charge,
            refund_amount
        ))

        conn.commit()

       
        # ==========================================
        # SEND CANCELLATION EMAIL TO PARTNERS
        # ==========================================

        if os.getenv("EMAIL_NOTIFICATIONS_ENABLED", "false").lower() == "true":

            try:
                subject = (
                    f"GoJourney - Booking Cancelled | "
                    f"PNR: {booking['pnr']}"
                )

                body = f"""
                GOJOURNEY - BOOKING CANCELLATION NOTIFICATION

                A customer has cancelled a bus booking.

                Booking ID: {booking['booking_id']}
                PNR: {booking['pnr']}

                Customer Name: {booking['full_name']}
                Customer Email: {booking['email']}

                Bus Name: {booking['bus_name']}
                Bus Number: {booking['bus_number']}

                Route: {booking['source']} to {booking['destination']}

                Travel Date: {booking['travel_date']}
                Departure Time: {booking['departure_time']}

                Original Amount: Rs. {total_amount:.2f}
                Cancellation Charge: Rs. {cancellation_charge:.2f}
                Refund Amount: Rs. {refund_amount:.2f}

                Cancellation Status: CANCELLED
                Refund Status: PROCESSED

                GoJourney Online Bus Reservation System
                """

                send_partner_notifications(subject, body)

            except Exception:
                current_app.logger.exception(
                    "Cancellation notification failed for booking %s",
                    booking_id
                )

        else:
            current_app.logger.info(
                "Cancellation email notifications disabled."
            )

        # ==========================================
        # CANCELLATION SUCCESS MESSAGE
        # ==========================================

        print("================================")
        print("BOOKING CANCELLED SUCCESSFULLY")
        print("BOOKING ID:", booking_id)
        print("ORIGINAL AMOUNT:", total_amount)
        print("CANCELLATION CHARGE:", cancellation_charge)
        print("REFUND AMOUNT:", refund_amount)
        print("================================")

        flash(
            f"Booking cancelled successfully. "
            f"Refund amount: ₹{refund_amount:.2f}",
            "success"
        )

        return redirect(
            url_for(
                "booking.refund",
                booking_id=booking_id
            )
        )

    # ==========================================
    # ERROR HANDLING
    # ==========================================

    except Exception as e:

        if conn:
            conn.rollback()

        print("================================")
        print("CANCELLATION ERROR")
        print(e)
        print("================================")

        flash(
            f"Cancellation failed: {str(e)}",
            "error"
        )

        return redirect(
            url_for("booking.my_bookings")
        )

    # ==========================================
    # CLOSE DATABASE CONNECTION
    # ==========================================

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


@booking_bp.route("/refund-preview/<int:booking_id>")
def refund_preview(booking_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    conn = None
    cursor = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                b.booking_id,
                b.user_id,
                b.pnr,
                b.total_amount,
                b.admin_profit,
                b.status AS booking_status,

                s.travel_date,
                s.departure_time,
                s.arrival_time,

                bus.bus_name,
                bus.bus_number,

                r.source,
                r.destination

            FROM bookings b

            INNER JOIN schedules s
                ON b.schedule_id = s.schedule_id

            INNER JOIN buses bus
                ON s.bus_id = bus.bus_id

            INNER JOIN routes r
                ON s.route_id = r.route_id

            WHERE b.booking_id = %s
              AND b.user_id = %s

            LIMIT 1
        """, (
            booking_id,
            session["user_id"]
        ))

        booking = cursor.fetchone()

        if not booking:

            flash(
                "Booking not found.",
                "error"
            )

            return redirect(
                url_for("booking.my_bookings")
            )

        # -----------------------------------------
        # CALCULATE JOURNEY TIME
        # -----------------------------------------

        now = datetime.now()

        travel_date = booking["travel_date"]
        departure_time = booking["departure_time"]

        if isinstance(departure_time, timedelta):

            travel_datetime = (
                datetime.combine(
                    travel_date,
                    datetime.min.time()
                )
                + departure_time
            )

        else:

            travel_datetime = datetime.combine(
                travel_date,
                departure_time
            )

        hours_remaining = (
            travel_datetime - now
        ).total_seconds() / 3600

        # -----------------------------------------
        # CANCELLATION POLICY
        # -----------------------------------------

        if hours_remaining > 48:

            charge_percent = 10
            refund_percent = 90

        elif hours_remaining > 24:

            charge_percent = 25
            refund_percent = 75

        elif hours_remaining > 12:

            charge_percent = 50
            refund_percent = 50

        else:

            charge_percent = 75
            refund_percent = 25

        # -----------------------------------------
        # REFUND CALCULATION
        # -----------------------------------------

        original_amount = float(
            booking["total_amount"]
        )

        cancellation_charge = round(
            original_amount * charge_percent / 100,
            2
        )

        refund_amount = round(
            original_amount - cancellation_charge,
            2
        )

        # -----------------------------------------
        # REFUND PROCESSING TIME
        # -----------------------------------------

        refund_days = "5–7 working days"
        estimated_refund_date = datetime.now() + timedelta(days=7)
        return render_template(
            "refund.html",

            refund={
                "booking_id": booking["booking_id"],
                "pnr": booking["pnr"],

                "source": booking["source"],
                "destination": booking["destination"],

                "bus_name": booking["bus_name"],
                "bus_number": booking["bus_number"],

                "travel_date": booking["travel_date"],
                "departure_time": booking["departure_time"],
                "arrival_time": booking["arrival_time"],

                "original_amount": original_amount,

                "cancellation_charge": cancellation_charge,

                "refund_amount": refund_amount,

                "charge_percent": charge_percent,
                "refund_percent": refund_percent,

                "hours_remaining": round(
                    hours_remaining,
                    1
                ),

                "refund_days": refund_days,
                "refund_date": None,
                "estimated_refund_date": estimated_refund_date,

                "refund_status": "Estimated Refund"
            },
            is_preview=True
        )

    except Exception as e:

        print(
            "REFUND PREVIEW ERROR:",
            e
        )

        flash(
            f"Unable to calculate refund: {str(e)}",
            "error"
        )

        return redirect(
            url_for("booking.my_bookings")
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# ============================================================
# REFUND DETAILS
# ============================================================

@booking_bp.route("/refund/<int:booking_id>")
def refund(booking_id):

    if not login_required():
        return redirect(url_for("auth.login"))

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                rf.refund_id,
                rf.booking_id,
                rf.original_amount,
                rf.admin_profit,
                rf.cancellation_charge,
                rf.refund_amount,
                rf.status AS refund_status,
                rf.refund_date,
                b.pnr,
                b.status AS booking_status,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                bus.bus_name,
                bus.bus_number,
                r.source,
                r.destination
            FROM refunds rf
            JOIN bookings b ON rf.booking_id = b.booking_id
            JOIN schedules s ON b.schedule_id = s.schedule_id
            JOIN buses bus ON s.bus_id = bus.bus_id
            JOIN routes r ON s.route_id = r.route_id
            WHERE rf.booking_id = %s
              AND b.user_id = %s
            ORDER BY rf.refund_id DESC
            LIMIT 1
        """, (booking_id, session["user_id"]))

        refund_data = cursor.fetchone()

        if not refund_data:
            flash("Refund details not found.", "error")
            return redirect(url_for("booking.my_bookings"))

        return render_template("refund.html", refund=refund_data)

    except Exception as e:
        print("REFUND ERROR:", e)
        flash(f"Unable to load refund details: {str(e)}", "error")
        return redirect(url_for("booking.my_bookings"))

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@booking_bp.route("/payment", methods=["GET", "POST"])
def payment_page():

    if not login_required():
        return redirect(url_for("auth.login"))

    # POST comes from booking_confirmation.html.
    # Save booking/passenger information temporarily in the session so the
    # payment form does not need to expose passenger data as editable fields.
    if request.method == "POST":

        schedule_id = request.form.get("schedule_id", "").strip()
        selected_seats = request.form.get("selected_seats", "").strip()

        if not schedule_id or not selected_seats:
            flash("Invalid payment request.", "error")
            return redirect(url_for("booking.search"))

        seats = [seat.strip() for seat in selected_seats.split(",") if seat.strip()]

        if not seats:
            flash("Please select at least one seat.", "error")
            return redirect(url_for("booking.search"))

        names = request.form.getlist("passenger_name")
        ages = request.form.getlist("passenger_age")
        genders = request.form.getlist("passenger_gender")
        phones = request.form.getlist("passenger_phone")

        if not (
            len(names) == len(seats)
            and len(ages) == len(seats)
            and len(genders) == len(seats)
            and len(phones) == len(seats)
        ):
            flash("Passenger information is incomplete.", "error")
            return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

        passengers = []

        for i, seat in enumerate(seats):
            name = names[i].strip()
            age = ages[i].strip()
            gender = genders[i].strip()
            phone = phones[i].strip()

            if not name or not age or not gender or not phone:
                flash(f"Please complete details for seat {seat}.", "error")
                return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

            if not age.isdigit() or int(age) < 1 or int(age) > 100:
                flash(f"Invalid age for seat {seat}.", "error")
                return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

            if gender not in ["Male", "Female", "Other"]:
                flash(f"Invalid gender for seat {seat}.", "error")
                return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

            if not phone.isdigit() or len(phone) != 10:
                flash(f"Invalid phone number for seat {seat}.", "error")
                return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

            passengers.append({
                "seat": seat,
                "name": name,
                "age": int(age),
                "gender": gender,
                "phone": phone
            })

        session["pending_booking"] = {
            "schedule_id": str(schedule_id),
            "selected_seats": ",".join(seats),
            "passengers": passengers
        }

    # GET is used when payment validation fails. Restore the saved booking.
    pending = session.get("pending_booking", {})

    schedule_id = str(pending.get("schedule_id", ""))
    selected_seats = pending.get("selected_seats", "")
    seats = [seat.strip() for seat in selected_seats.split(",") if seat.strip()]
    passengers = pending.get("passengers", [])

    if not schedule_id or not seats or len(passengers) != len(seats):
        flash("Your booking session has expired. Please select the bus again.", "error")
        session.pop("pending_booking", None)
        return redirect(url_for("booking.search"))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status,
                b.bus_name,
                b.bus_number,
                r.source,
                r.destination
            FROM schedules s
            JOIN buses b ON s.bus_id = b.bus_id
            JOIN routes r ON s.route_id = r.route_id
            WHERE s.schedule_id = %s
            AND s.status = 'ACTIVE'
            AND b.status = 'ACTIVE'
            AND r.status = 'ACTIVE'
            LIMIT 1
        """, (schedule_id,))

        schedule = cursor.fetchone()

        if not schedule or schedule["status"] != "ACTIVE":
            session.pop("pending_booking", None)
            flash("This bus schedule is no longer available.", "error")
            return redirect(url_for("booking.search"))

        placeholders = ",".join(["%s"] * len(seats))
        cursor.execute(
            f"""
            SELECT seat_id, seat_number, status
            FROM seats
            WHERE schedule_id = %s
            AND seat_number IN ({placeholders})
            """,
            [schedule_id] + seats
        )
        seat_rows = cursor.fetchall()

        if len(seat_rows) != len(seats):
            session.pop("pending_booking", None)
            flash("One or more selected seats are invalid.", "error")
            return redirect(url_for("booking.search"))

        for seat in seat_rows:
            if seat["status"] != "AVAILABLE":
                session.pop("pending_booking", None)
                flash(f"Seat {seat['seat_number']} is no longer available.", "error")
                return redirect(url_for("booking.seat_selection", schedule_id=schedule_id))

        total_amount = round(float(schedule["fare"]) * len(seats), 2)

        return render_template(
            "payment.html",
            schedule=schedule,
            passengers=passengers,
            seat_rows=seat_rows,
            selected_seats=seats,
            total_amount=total_amount
        )

    except Exception as e:
        print("PAYMENT PAGE ERROR:", e)
        flash("Unable to open payment page.", "error")
        return redirect(url_for("booking.search"))

    finally:
        cursor.close()
        conn.close()


@booking_bp.route("/bus-details")
def bus_details():

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status,

                b.bus_id,
                b.bus_name,
                b.bus_number,
                b.bus_type,

                r.route_id,
                r.source,
                r.destination,
                r.distance_km

            FROM schedules s

            JOIN buses b
                ON s.bus_id = b.bus_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE s.status = 'ACTIVE'
            AND b.status = 'ACTIVE'
            AND r.status = 'ACTIVE'

            AND (
                s.travel_date > CURDATE()
                OR (
                    s.travel_date = CURDATE()
                    AND s.departure_time >= CURTIME()
                )
            )

            ORDER BY
                s.travel_date ASC,
                s.departure_time ASC
        """)

        buses = cursor.fetchall()

        return render_template(
            "bus_details.html",
            buses=buses
        )

    except Exception as e:

        print("BUS DETAILS ERROR:", repr(e))

        flash("Unable to load bus details.", "error")

        return redirect(url_for("index"))

    finally:

        cursor.close()
        conn.close()
