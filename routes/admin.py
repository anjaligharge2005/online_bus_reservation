from flask import Blueprint, render_template, request, redirect, url_for, flash, session,Response,jsonify
from werkzeug.security import check_password_hash
from database.db import get_db_connection
import pandas as pd
import csv
import io

admin_bp = Blueprint("admin", __name__)


def admin_required():
    return "admin_id" in session


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT admin_id,email,password_hash FROM admins WHERE email=%s AND is_active=1 LIMIT 1",
                (email,)
            )
            admin = cursor.fetchone()

            if not admin or not check_password_hash(admin["password_hash"], password):
                flash("Invalid admin credentials.", "error")
                return render_template("admin/login.html")

            session.clear()
            session["admin_id"] = admin["admin_id"]
            session["admin_email"] = admin["email"]
            return redirect(url_for("admin.dashboard"))
        finally:
            cursor.close()
            conn.close()

    return render_template("admin/login.html")


@admin_bp.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@admin_bp.get("/dashboard")
def dashboard():
    if not admin_required():
        return redirect(url_for("admin.login"))

    conn=get_db_connection()
    cursor=conn.cursor(dictionary=True)
    try:
        queries = {
            "users":"SELECT COUNT(*) c FROM users",
            "buses":"SELECT COUNT(*) c FROM buses",
            "bookings":"SELECT COUNT(*) c FROM bookings",
            "cancellations":"SELECT COUNT(*) c FROM cancellations",
            "revenue":"SELECT COALESCE(SUM(total_amount),0) c FROM bookings WHERE status='CONFIRMED'",
            "profit":"SELECT COALESCE(SUM(admin_profit),0) c FROM bookings WHERE status='CONFIRMED'"
        }
        stats={}
        for key,q in queries.items():
            cursor.execute(q)
            stats[key]=cursor.fetchone()["c"]
        return render_template("admin/dashboard.html", stats=stats)
    finally:
        cursor.close(); conn.close()


@admin_bp.route("/buses")
def buses():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        if search:

            search_value = f"%{search}%"

            cursor.execute("""
                SELECT
                    bus_id,
                    bus_name,
                    bus_number,
                    bus_type,
                    total_seats,
                    status,
                    created_at
                FROM buses
                WHERE bus_name LIKE %s
                   OR bus_number LIKE %s
                   OR bus_type LIKE %s
                ORDER BY bus_id DESC
            """, (
                search_value,
                search_value,
                search_value
            ))

        else:

            cursor.execute("""
                SELECT
                    bus_id,
                    bus_name,
                    bus_number,
                    bus_type,
                    total_seats,
                    status,
                    created_at
                FROM buses
                ORDER BY bus_id DESC
            """)

        buses = cursor.fetchall()


        # Statistics

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM buses
        """)

        total_buses = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM buses
            WHERE status = 'ACTIVE'
        """)

        active_buses = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM buses
            WHERE status != 'ACTIVE'
        """)

        inactive_buses = cursor.fetchone()["total"]


        cursor.execute("""
            SELECT COUNT(DISTINCT bus_type) AS total
            FROM buses
        """)

        bus_types = cursor.fetchone()["total"]


        return render_template(
            "admin/buses.html",
            buses=buses,
            total_buses=total_buses,
            active_buses=active_buses,
            inactive_buses=inactive_buses,
            bus_types=bus_types,
            search=search
        )

    except Exception as e:

        print("ADMIN BUSES ERROR:", repr(e))

        flash("Unable to load buses.", "error")

        return redirect(url_for("admin.dashboard"))

    finally:

        cursor.close()
        conn.close()


# ============================================================
# ADD BUS
# ============================================================

@admin_bp.route("/buses/add", methods=["GET", "POST"])
def add_bus():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    if request.method == "POST":

        bus_name = request.form.get("bus_name", "").strip()
        bus_number = request.form.get("bus_number", "").strip().upper()
        bus_type = request.form.get("bus_type", "").strip()
        total_seats = request.form.get("total_seats", "").strip()
        status = request.form.get("status", "ACTIVE").strip()

        # Validation
        if not bus_name or not bus_number or not bus_type or not total_seats:
            flash("All fields are required.", "error")
            return render_template("admin/add_bus.html")

        try:
            total_seats = int(total_seats)

            if total_seats <= 0:
                flash("Total seats must be greater than 0.", "error")
                return render_template("admin/add_bus.html")

        except ValueError:
            flash("Total seats must be a valid number.", "error")
            return render_template("admin/add_bus.html")

        conn = get_db_connection()
        cursor = conn.cursor()

        try:

            # Check duplicate bus number
            cursor.execute("""
                SELECT bus_id
                FROM buses
                WHERE bus_number = %s
            """, (bus_number,))

            existing_bus = cursor.fetchone()

            if existing_bus:
                flash("Bus number already exists.", "error")
                return render_template(
                    "admin/add_bus.html",
                    bus_name=bus_name,
                    bus_number=bus_number,
                    bus_type=bus_type,
                    total_seats=total_seats,
                    status=status
                )

            # Insert bus
            cursor.execute("""
                INSERT INTO buses
                (
                    bus_name,
                    bus_number,
                    bus_type,
                    total_seats,
                    status
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                bus_name,
                bus_number,
                bus_type,
                total_seats,
                status
            ))

            bus_id = cursor.lastrowid

            conn.commit()

            flash(
                f"Bus '{bus_name}' added successfully.",
                "success"
            )

            return redirect(url_for("admin.buses"))

        except Exception as e:

            conn.rollback()

            print("ADD BUS ERROR:", repr(e))

            flash(
                "Unable to add bus. Please try again.",
                "error"
            )

            return render_template(
                "admin/add_bus.html",
                bus_name=bus_name,
                bus_number=bus_number,
                bus_type=bus_type,
                total_seats=total_seats,
                status=status
            )

        finally:
            cursor.close()
            conn.close()

    return render_template("admin/add_bus.html")


# ============================================================
# EDIT BUS
# ============================================================

@admin_bp.route("/buses/edit/<int:bus_id>", methods=["GET", "POST"])
def edit_bus(bus_id):

    # --------------------------------------------------------
    # ADMIN LOGIN CHECK
    # --------------------------------------------------------
    if not admin_required():
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # GET SELECTED BUS
        # ----------------------------------------------------
        cursor.execute("""
            SELECT
                bus_id,
                bus_name,
                bus_number,
                bus_type,
                total_seats,
                status
            FROM buses
            WHERE bus_id = %s
        """, (bus_id,))

        bus = cursor.fetchone()

        # ----------------------------------------------------
        # BUS NOT FOUND
        # ----------------------------------------------------
        if not bus:

            flash("Bus not found.", "error")

            return redirect(
                url_for("admin.buses")
            )

        # ====================================================
        # POST → UPDATE BUS
        # ====================================================

        if request.method == "POST":

            bus_name = request.form.get(
                "bus_name", ""
            ).strip()

            bus_number = request.form.get(
                "bus_number", ""
            ).strip().upper()

            bus_type = request.form.get(
                "bus_type", ""
            ).strip()

            total_seats = request.form.get(
                "total_seats", ""
            ).strip()

            status = request.form.get(
                "status", "ACTIVE"
            ).strip().upper()

            # ------------------------------------------------
            # REQUIRED FIELD VALIDATION
            # ------------------------------------------------
            if not bus_name:

                flash(
                    "Bus name is required.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            if not bus_number:

                flash(
                    "Bus number is required.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            if not bus_type:

                flash(
                    "Please select a bus type.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            if not total_seats:

                flash(
                    "Total seats are required.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            # ------------------------------------------------
            # TOTAL SEATS VALIDATION
            # ------------------------------------------------
            try:

                total_seats = int(total_seats)

            except ValueError:

                flash(
                    "Total seats must be a valid number.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            if total_seats < 1 or total_seats > 100:

                flash(
                    "Total seats must be between 1 and 100.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            # ------------------------------------------------
            # BUS TYPE VALIDATION
            # ------------------------------------------------
            allowed_bus_types = [
                "AC Seater",
                "AC Sleeper",
                "Non-AC Seater",
                "Non-AC Sleeper",
                "Volvo"
            ]

            if bus_type not in allowed_bus_types:

                flash(
                    "Invalid bus type selected.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            # ------------------------------------------------
            # STATUS VALIDATION
            # ------------------------------------------------
            if status not in ["ACTIVE", "INACTIVE"]:

                flash(
                    "Invalid bus status.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            # =================================================
            # DUPLICATE BUS NUMBER CHECK
            # =================================================

            cursor.execute("""
                SELECT bus_id
                FROM buses
                WHERE UPPER(TRIM(bus_number))
                      = UPPER(TRIM(%s))
                  AND bus_id != %s
                LIMIT 1
            """, (
                bus_number,
                bus_id
            ))

            duplicate_bus = cursor.fetchone()

            if duplicate_bus:

                flash(
                    "This bus number already exists.",
                    "error"
                )

                return render_template(
                    "admin/edit_bus.html",
                    bus=bus
                )

            # =================================================
            # UPDATE DATABASE
            # =================================================

            cursor.execute("""
                UPDATE buses
                SET
                    bus_name = %s,
                    bus_number = %s,
                    bus_type = %s,
                    total_seats = %s,
                    status = %s
                WHERE bus_id = %s
            """, (
                bus_name,
                bus_number,
                bus_type,
                total_seats,
                status,
                bus_id
            ))

            # ------------------------------------------------
            # SAVE CHANGES
            # ------------------------------------------------
            conn.commit()

            flash(
                "Bus updated successfully.",
                "success"
            )

            # ------------------------------------------------
            # GO BACK TO BUS LIST
            # ------------------------------------------------
            return redirect(
                url_for("admin.buses")
            )

        # ====================================================
        # GET → SHOW EDIT PAGE
        # ====================================================

        return render_template(
            "admin/edit_bus.html",
            bus=bus
        )

    except Exception as e:

        # ----------------------------------------------------
        # ROLLBACK IF ERROR
        # ----------------------------------------------------
        conn.rollback()

        print(
            "EDIT BUS ERROR:",
            e
        )

        flash(
            f"Error updating bus: {e}",
            "error"
        )

        return redirect(
            url_for("admin.buses")
        )

    finally:

        cursor.close()
        conn.close()
# ============================================================
# DELETE BUS
# ============================================================

@admin_bp.route("/buses/delete/<int:bus_id>", methods=["POST"])
def delete_bus(bus_id):

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # Check bus
        cursor.execute("""
            SELECT bus_id, bus_name, bus_number
            FROM buses
            WHERE bus_id = %s
        """, (bus_id,))

        bus = cursor.fetchone()

        if not bus:
            flash("Bus not found.", "error")
            return redirect(url_for("admin.buses"))

        # Check whether schedules exist
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM schedules
            WHERE bus_id = %s
        """, (bus_id,))

        schedule_count = cursor.fetchone()["total"]

        if schedule_count > 0:

            flash(
                "This bus cannot be deleted because schedules are linked to it. "
                "Deactivate the bus instead.",
                "error"
            )

            return redirect(url_for("admin.buses"))

        # Delete seats belonging to schedules is not needed
        # because schedule_count is zero.

        cursor.execute("""
            DELETE FROM buses
            WHERE bus_id = %s
        """, (bus_id,))

        conn.commit()

        flash(
            f"Bus '{bus['bus_name']}' deleted successfully.",
            "success"
        )

        return redirect(url_for("admin.buses"))

    except Exception as e:

        conn.rollback()

        print("DELETE BUS ERROR:", repr(e))

        flash(
            "Unable to delete bus. It may be linked with other records.",
            "error"
        )

        return redirect(url_for("admin.buses"))

    finally:
        cursor.close()
        conn.close()


# ============================================================
# ROUTES MANAGEMENT
# ============================================================

@admin_bp.route("/routes")
def routes():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ====================================================
        # SEARCH ROUTES
        # ====================================================

        if search:

            search_value = f"%{search}%"

            cursor.execute("""
                SELECT
                    route_id,
                    source,
                    destination,
                    distance_km,
                    status,
                    created_at
                FROM routes
                WHERE
                    source LIKE %s
                    OR destination LIKE %s
                ORDER BY route_id DESC
            """, (
                search_value,
                search_value
            ))

        else:

            cursor.execute("""
                SELECT
                    route_id,
                    source,
                    destination,
                    distance_km,
                    status,
                    created_at
                FROM routes
                ORDER BY route_id DESC
            """)

        routes = cursor.fetchall()

        # ====================================================
        # TOTAL ROUTES
        # ====================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM routes
        """)

        total_routes = cursor.fetchone()["total"]

        # ====================================================
        # ACTIVE ROUTES
        # ====================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM routes
            WHERE status = 'ACTIVE'
        """)

        active_routes = cursor.fetchone()["total"]

        # ====================================================
        # INACTIVE ROUTES
        # ====================================================

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM routes
            WHERE status != 'ACTIVE'
        """)

        inactive_routes = cursor.fetchone()["total"]

        return render_template(
            "admin/routes.html",
            routes=routes,
            total_routes=total_routes,
            active_routes=active_routes,
            inactive_routes=inactive_routes,
            search=search
        )

    except Exception as e:

        print("ADMIN ROUTES ERROR:", repr(e))

        flash(
            "Unable to load routes.",
            "error"
        )

        return redirect(
            url_for("admin.dashboard")
        )

    finally:

        cursor.close()
        conn.close()


# ============================================================
# ADD ROUTE
# ============================================================

@admin_bp.route("/routes/add", methods=["GET", "POST"])
def add_route():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    if request.method == "POST":

        source = request.form.get(
            "source",
            ""
        ).strip()

        destination = request.form.get(
            "destination",
            ""
        ).strip()

        distance_km = request.form.get(
            "distance_km",
            ""
        ).strip()

        status = request.form.get(
            "status",
            "ACTIVE"
        ).strip()

        # ====================================================
        # VALIDATION
        # ====================================================

        if not source or not destination:

            flash(
                "Source and destination are required.",
                "error"
            )

            return render_template(
                "admin/add_route.html",
                source=source,
                destination=destination,
                distance_km=distance_km,
                status=status
            )

        # Source and destination cannot be same

        if source.lower() == destination.lower():

            flash(
                "Source and destination cannot be the same.",
                "error"
            )

            return render_template(
                "admin/add_route.html",
                source=source,
                destination=destination,
                distance_km=distance_km,
                status=status
            )

        # ====================================================
        # DISTANCE VALIDATION
        # ====================================================

        if distance_km:

            try:

                distance_km = float(distance_km)

                if distance_km <= 0:

                    flash(
                        "Distance must be greater than 0.",
                        "error"
                    )

                    return render_template(
                        "admin/add_route.html",
                        source=source,
                        destination=destination,
                        distance_km=distance_km,
                        status=status
                    )

            except ValueError:

                flash(
                    "Distance must be a valid number.",
                    "error"
                )

                return render_template(
                    "admin/add_route.html",
                    source=source,
                    destination=destination,
                    distance_km=distance_km,
                    status=status
                )

        else:

            distance_km = None

        # ====================================================
        # DATABASE
        # ====================================================

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        try:

            # Check duplicate route

            cursor.execute("""
                SELECT route_id
                FROM routes
                WHERE
                    LOWER(source) = LOWER(%s)
                    AND LOWER(destination) = LOWER(%s)
            """, (
                source,
                destination
            ))

            existing_route = cursor.fetchone()

            if existing_route:

                flash(
                    "This route already exists.",
                    "error"
                )

                return render_template(
                    "admin/add_route.html",
                    source=source,
                    destination=destination,
                    distance_km=distance_km,
                    status=status
                )

            # Insert route

            cursor.execute("""
                INSERT INTO routes
                (
                    source,
                    destination,
                    distance_km,
                    status
                )
                VALUES (%s, %s, %s, %s)
            """, (
                source,
                destination,
                distance_km,
                status
            ))

            conn.commit()

            flash(
                f"Route {source} → {destination} added successfully.",
                "success"
            )

            return redirect(
                url_for("admin.routes")
            )

        except Exception as e:

            conn.rollback()

            print(
                "ADD ROUTE ERROR:",
                repr(e)
            )

            flash(
                "Unable to add route. Please try again.",
                "error"
            )

            return render_template(
                "admin/add_route.html",
                source=source,
                destination=destination,
                distance_km=distance_km,
                status=status
            )

        finally:

            cursor.close()
            conn.close()

    return render_template(
        "admin/add_route.html"
    )


# ============================================================
# EDIT ROUTE
# ============================================================

@admin_bp.route(
    "/routes/edit/<int:route_id>",
    methods=["GET", "POST"]
)
def edit_route(route_id):

    if not admin_required():
        flash(
            "Please login as admin first.",
            "error"
        )

        return redirect(
            url_for("admin.login")
        )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ====================================================
        # GET EXISTING ROUTE
        # ====================================================

        cursor.execute("""
            SELECT
                route_id,
                source,
                destination,
                distance_km,
                status,
                created_at
            FROM routes
            WHERE route_id = %s
        """, (
            route_id,
        ))

        route = cursor.fetchone()

        if not route:

            flash(
                "Route not found.",
                "error"
            )

            return redirect(
                url_for("admin.routes")
            )

        # ====================================================
        # POST
        # ====================================================

        if request.method == "POST":

            source = request.form.get(
                "source",
                ""
            ).strip()

            destination = request.form.get(
                "destination",
                ""
            ).strip()

            distance_km = request.form.get(
                "distance_km",
                ""
            ).strip()

            status = request.form.get(
                "status",
                "ACTIVE"
            ).strip()

            # Validation

            if not source or not destination:

                flash(
                    "Source and destination are required.",
                    "error"
                )

                route.update({
                    "source": source,
                    "destination": destination,
                    "distance_km": distance_km,
                    "status": status
                })

                return render_template(
                    "admin/edit_route.html",
                    route=route
                )

            # Same source/destination

            if source.lower() == destination.lower():

                flash(
                    "Source and destination cannot be the same.",
                    "error"
                )

                route.update({
                    "source": source,
                    "destination": destination,
                    "distance_km": distance_km,
                    "status": status
                })

                return render_template(
                    "admin/edit_route.html",
                    route=route
                )

            # Distance

            if distance_km:

                try:

                    distance_km = float(
                        distance_km
                    )

                    if distance_km <= 0:

                        flash(
                            "Distance must be greater than 0.",
                            "error"
                        )

                        route.update({
                            "source": source,
                            "destination": destination,
                            "distance_km": distance_km,
                            "status": status
                        })

                        return render_template(
                            "admin/edit_route.html",
                            route=route
                        )

                except ValueError:

                    flash(
                        "Distance must be a valid number.",
                        "error"
                    )

                    route.update({
                        "source": source,
                        "destination": destination,
                        "distance_km": distance_km,
                        "status": status
                    })

                    return render_template(
                        "admin/edit_route.html",
                        route=route
                    )

            else:

                distance_km = None

            # =================================================
            # DUPLICATE ROUTE CHECK
            # =================================================

            cursor.execute("""
                SELECT route_id
                FROM routes
                WHERE
                    LOWER(source) = LOWER(%s)
                    AND LOWER(destination) = LOWER(%s)
                    AND route_id != %s
            """, (
                source,
                destination,
                route_id
            ))

            duplicate = cursor.fetchone()

            if duplicate:

                flash(
                    "Another route with the same source and destination already exists.",
                    "error"
                )

                route.update({
                    "source": source,
                    "destination": destination,
                    "distance_km": distance_km,
                    "status": status
                })

                return render_template(
                    "admin/edit_route.html",
                    route=route
                )

            # =================================================
            # UPDATE
            # =================================================

            cursor.execute("""
                UPDATE routes
                SET
                    source = %s,
                    destination = %s,
                    distance_km = %s,
                    status = %s
                WHERE route_id = %s
            """, (
                source,
                destination,
                distance_km,
                status,
                route_id
            ))

            conn.commit()

            flash(
                f"Route {source} → {destination} updated successfully.",
                "success"
            )

            return redirect(
                url_for("admin.routes")
            )

        # ====================================================
        # GET
        # ====================================================

        return render_template(
            "admin/edit_route.html",
            route=route
        )

    except Exception as e:

        conn.rollback()

        print(
            "EDIT ROUTE ERROR:",
            repr(e)
        )

        flash(
            "Unable to update route.",
            "error"
        )

        return redirect(
            url_for("admin.routes")
        )

    finally:

        cursor.close()
        conn.close()


# ============================================================
# DELETE ROUTE
# ============================================================

@admin_bp.route(
    "/routes/delete/<int:route_id>",
    methods=["POST"]
)
def delete_route(route_id):

    if not admin_required():
        flash(
            "Please login as admin first.",
            "error"
        )
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # 1. CHECK ROUTE
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                route_id,
                source,
                destination
            FROM routes
            WHERE route_id = %s
        """, (route_id,))

        route = cursor.fetchone()

        if not route:
            flash(
                "Route not found.",
                "error"
            )
            return redirect(url_for("admin.routes"))


        # ----------------------------------------------------
        # 2. CHECK BOOKINGS THROUGH SCHEDULES
        # ----------------------------------------------------

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM bookings b
            INNER JOIN schedules s
                ON b.schedule_id = s.schedule_id
            WHERE s.route_id = %s
        """, (route_id,))

        booking_count = cursor.fetchone()["total"]


        if booking_count > 0:

            flash(
                "This route cannot be deleted because bookings are linked to it. "
                "Deactivate the route instead.",
                "error"
            )

            return redirect(
                url_for("admin.routes")
            )


        # ----------------------------------------------------
        # 3. GET LINKED SCHEDULES
        # ----------------------------------------------------

        cursor.execute("""
            SELECT schedule_id
            FROM schedules
            WHERE route_id = %s
        """, (route_id,))

        schedules = cursor.fetchall()


        # ----------------------------------------------------
        # 4. DELETE SEATS OF LINKED SCHEDULES
        # ----------------------------------------------------

        for schedule in schedules:

            cursor.execute("""
                DELETE FROM seats
                WHERE schedule_id = %s
            """, (
                schedule["schedule_id"],
            ))


        # ----------------------------------------------------
        # 5. DELETE SCHEDULES
        # ----------------------------------------------------

        cursor.execute("""
            DELETE FROM schedules
            WHERE route_id = %s
        """, (route_id,))


        # ----------------------------------------------------
        # 6. DELETE ROUTE
        # ----------------------------------------------------

        cursor.execute("""
            DELETE FROM routes
            WHERE route_id = %s
        """, (route_id,))


        # ----------------------------------------------------
        # 7. COMMIT
        # ----------------------------------------------------

        conn.commit()


        flash(
            f"Route {route['source']} → "
            f"{route['destination']} deleted successfully.",
            "success"
        )

        return redirect(
            url_for("admin.routes")
        )


    except Exception as e:

        conn.rollback()

        print(
            "DELETE ROUTE ERROR:",
            repr(e)
        )

        flash(
            "Unable to delete route. "
            "It may be linked with other records.",
            "error"
        )

        return redirect(
            url_for("admin.routes")
        )


    finally:

        cursor.close()
        conn.close()

# ============================================================
# ADD NEW SCHEDULE
# ============================================================

@admin_bp.route("/schedules/add", methods=["GET", "POST"])
def add_schedule():

    # --------------------------------------------------------
    # ADMIN LOGIN CHECK
    # --------------------------------------------------------

    if not admin_required():

        flash(
            "Please login as admin first.",
            "error"
        )

        return redirect(
            url_for("admin.login")
        )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ====================================================
        # POST = CREATE NEW SCHEDULE
        # ====================================================

        if request.method == "POST":

            bus_id = request.form.get(
                "bus_id",
                ""
            ).strip()

            route_id = request.form.get(
                "route_id",
                ""
            ).strip()

            travel_date = request.form.get(
                "travel_date",
                ""
            ).strip()

            departure_time = request.form.get(
                "departure_time",
                ""
            ).strip()

            arrival_time = request.form.get(
                "arrival_time",
                ""
            ).strip()

            fare = request.form.get(
                "fare",
                ""
            ).strip()

            status = request.form.get(
                "status",
                "ACTIVE"
            ).strip().upper()


            # =================================================
            # BASIC VALIDATION
            # =================================================

            if not bus_id:
                flash(
                    "Please select a bus.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if not route_id:
                flash(
                    "Please select a route.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if not travel_date:
                flash(
                    "Please select travel date.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if not departure_time:
                flash(
                    "Please enter departure time.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if not arrival_time:
                flash(
                    "Please enter arrival time.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if not fare:
                flash(
                    "Please enter fare.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CONVERT BUS ID
            # =================================================

            try:

                bus_id = int(bus_id)

            except ValueError:

                flash(
                    "Invalid bus selected.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CONVERT ROUTE ID
            # =================================================

            try:

                route_id = int(route_id)

            except ValueError:

                flash(
                    "Invalid route selected.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CONVERT FARE
            # =================================================

            try:

                fare = float(fare)

            except ValueError:

                flash(
                    "Fare must be a valid number.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if fare <= 0:

                flash(
                    "Fare must be greater than 0.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # STATUS VALIDATION
            # =================================================

            allowed_statuses = [
                "ACTIVE",
                "INACTIVE"
            ]

            if status not in allowed_statuses:

                flash(
                    "Invalid schedule status.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CHECK BUS
            # =================================================

            cursor.execute("""
                SELECT
                    bus_id,
                    bus_name,
                    bus_number,
                    bus_type,
                    total_seats,
                    status
                FROM buses
                WHERE bus_id = %s
            """, (
                bus_id,
            ))

            bus = cursor.fetchone()


            if not bus:

                flash(
                    "Selected bus does not exist.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # Only ACTIVE bus can be scheduled

            if bus["status"] != "ACTIVE":

                flash(
                    "Selected bus is inactive. Please select an active bus.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CHECK ROUTE
            # =================================================

            cursor.execute("""
                SELECT
                    route_id,
                    source,
                    destination,
                    status
                FROM routes
                WHERE route_id = %s
            """, (
                route_id,
            ))

            route = cursor.fetchone()


            if not route:

                flash(
                    "Selected route does not exist.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # Only ACTIVE route can be scheduled

            if route["status"] != "ACTIVE":

                flash(
                    "Selected route is inactive. Please select an active route.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CHECK DATE
            # =================================================

            from datetime import datetime

            try:

                selected_date = datetime.strptime(
                    travel_date,
                    "%Y-%m-%d"
                ).date()

            except ValueError:

                flash(
                    "Invalid travel date.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            if selected_date < datetime.now().date():

                flash(
                    "Travel date cannot be in the past.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CHECK TIME
            # =================================================

            if departure_time == arrival_time:

                flash(
                    "Departure and arrival time cannot be the same.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # CHECK DUPLICATE SCHEDULE
            #
            # Same bus + route + date + departure time
            # should not exist twice.
            # =================================================

            cursor.execute("""
                SELECT schedule_id
                FROM schedules
                WHERE
                    bus_id = %s
                    AND route_id = %s
                    AND travel_date = %s
                    AND departure_time = %s
            """, (
                bus_id,
                route_id,
                travel_date,
                departure_time
            ))

            duplicate = cursor.fetchone()


            if duplicate:

                flash(
                    "A schedule with the same bus, route, date and departure time already exists.",
                    "error"
                )

                return redirect(
                    url_for("admin.add_schedule")
                )


            # =================================================
            # INSERT NEW SCHEDULE
            # =================================================

            cursor.execute("""
                INSERT INTO schedules
                (
                    bus_id,
                    route_id,
                    travel_date,
                    departure_time,
                    arrival_time,
                    fare,
                    status
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
            """, (
                bus_id,
                route_id,
                travel_date,
                departure_time,
                arrival_time,
                fare,
                status
            ))
            # =================================================
            # CREATE SEATS FOR NEW SCHEDULE
            # =================================================

            schedule_id = cursor.lastrowid

            total_seats = int(bus["total_seats"])

            for seat_number in range(1, total_seats + 1):

                cursor.execute("""
                    INSERT INTO seats
                    (
                        schedule_id,
                        seat_number,
                        status
                    )
                    VALUES
                    (
                        %s,
                        %s,
                        'AVAILABLE'
                    )
                """, (
                    schedule_id,
                    seat_number
                ))

            conn.commit()


            # =================================================
            # SUCCESS
            # =================================================

            flash(
                "New schedule added successfully.",
                "success"
            )

            return redirect(
                url_for("admin.schedules")
            )


        # ====================================================
        # GET ACTIVE BUS LIST
        # ====================================================

        cursor.execute("""
            SELECT
                bus_id,
                bus_name,
                bus_number,
                bus_type
            FROM buses
            WHERE status = 'ACTIVE'
            ORDER BY bus_name ASC
        """)

        buses = cursor.fetchall()


        # ====================================================
        # GET ACTIVE ROUTE LIST
        # ====================================================

        cursor.execute("""
            SELECT
                route_id,
                source,
                destination
            FROM routes
            WHERE status = 'ACTIVE'
            ORDER BY source ASC, destination ASC
        """)

        routes = cursor.fetchall()


        # ====================================================
        # SHOW ADD SCHEDULE PAGE
        # ====================================================

        return render_template(
            "admin/add_schedule.html",
            buses=buses,
            routes=routes
        )


    except Exception as e:

        conn.rollback()

        print(
            "ADD SCHEDULE ERROR:",
            repr(e)
        )

        flash(
            "Unable to add schedule.",
            "error"
        )

        return redirect(
            url_for("admin.schedules")
        )


    finally:

        cursor.close()
        conn.close()


@admin_bp.get("/schedules")
def schedules():

    if not admin_required():
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ====================================================
        # AUTOMATIC SCHEDULE COMPLETION
        # ====================================================

        cursor.execute("""
            UPDATE schedules
            SET status = 'Complete'
            WHERE TIMESTAMP(travel_date, arrival_time) < NOW()
              AND status NOT IN ('Complete', 'Cancelled')
        """)

        conn.commit()

        # ====================================================
        # FETCH ALL SCHEDULES
        # ====================================================

        cursor.execute("""
            SELECT
                s.schedule_id,
                s.bus_id,
                s.route_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,
                s.status,

                b.bus_name,
                b.bus_number,
                b.bus_type,
                b.status AS bus_status,

                r.source,
                r.destination,
                r.status AS route_status

            FROM schedules s

            JOIN buses b
                ON b.bus_id = s.bus_id

            JOIN routes r
                ON r.route_id = s.route_id

            ORDER BY
                s.travel_date DESC,
                s.departure_time ASC
        """)

        schedules_data = cursor.fetchall()

        return render_template(
            "admin/schedules.html",
            schedules=schedules_data
        )

    except Exception as e:

        conn.rollback()

        print("ADMIN SCHEDULES ERROR:", repr(e))

        flash("Unable to load schedules.", "error")

        return redirect(url_for("admin.dashboard"))

    finally:

        cursor.close()
        conn.close()

# ============================================================
# EDIT / UPDATE SCHEDULE
# ============================================================

@admin_bp.route("/schedules/edit/<int:schedule_id>", methods=["GET", "POST"])
def edit_schedule(schedule_id):

    # --------------------------------------------------------
    # ADMIN LOGIN CHECK
    # --------------------------------------------------------

    if not admin_required():

        flash(
            "Please login as admin first.",
            "error"
        )

        return redirect(
            url_for("admin.login")
        )


    conn = get_db_connection()

    cursor = conn.cursor(dictionary=True)


    try:

        # ====================================================
        # GET EXISTING SCHEDULE
        # ====================================================

        cursor.execute("""
            SELECT
                s.schedule_id,
                s.bus_id,
                s.route_id,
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
                ON b.bus_id = s.bus_id

            JOIN routes r
                ON r.route_id = s.route_id

            WHERE s.schedule_id = %s
        """, (
            schedule_id,
        ))


        schedule = cursor.fetchone()


        # ----------------------------------------------------
        # SCHEDULE NOT FOUND
        # ----------------------------------------------------

        if not schedule:

            flash(
                "Schedule not found.",
                "error"
            )

            return redirect(
                url_for("admin.schedules")
            )


        # ====================================================
        # POST = UPDATE SCHEDULE
        # ====================================================

        if request.method == "POST":

            # ------------------------------------------------
            # GET FORM DATA
            # ------------------------------------------------

            bus_id = request.form.get(
                "bus_id",
                ""
            ).strip()

            route_id = request.form.get(
                "route_id",
                ""
            ).strip()

            travel_date = request.form.get(
                "travel_date",
                ""
            ).strip()

            departure_time = request.form.get(
                "departure_time",
                ""
            ).strip()

            arrival_time = request.form.get(
                "arrival_time",
                ""
            ).strip()

            fare = request.form.get(
                "fare",
                ""
            ).strip()

            status = request.form.get(
                "status",
                ""
            ).strip().upper()


            # =================================================
            # VALIDATION
            # =================================================

            if not bus_id:

                flash(
                    "Please select a bus.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if not route_id:

                flash(
                    "Please select a route.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if not travel_date:

                flash(
                    "Please select travel date.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if not departure_time:

                flash(
                    "Please enter departure time.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if not arrival_time:

                flash(
                    "Please enter arrival time.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if not fare:

                flash(
                    "Please enter fare.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # CONVERT IDs / FARE
            # =================================================

            try:

                bus_id = int(bus_id)

            except ValueError:

                flash(
                    "Invalid bus selected.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            try:

                route_id = int(route_id)

            except ValueError:

                flash(
                    "Invalid route selected.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            try:

                fare = float(fare)

            except ValueError:

                flash(
                    "Fare must be a valid number.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            if fare <= 0:

                flash(
                    "Fare must be greater than 0.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # STATUS VALIDATION
            # =================================================

            allowed_statuses = [
                "ACTIVE",
                "INACTIVE"
            ]


            if status not in allowed_statuses:

                flash(
                    "Invalid schedule status.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # CHECK BUS EXISTS
            # =================================================

            cursor.execute("""
                SELECT bus_id
                FROM buses
                WHERE bus_id = %s
            """, (
                bus_id,
            ))

            bus = cursor.fetchone()


            if not bus:

                flash(
                    "Selected bus does not exist.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # CHECK ROUTE EXISTS
            # =================================================

            cursor.execute("""
                SELECT
                    route_id,
                    source,
                    destination
                FROM routes
                WHERE route_id = %s
            """, (
                route_id,
            ))

            route = cursor.fetchone()


            if not route:

                flash(
                    "Selected route does not exist.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # CHECK DATE + TIME
            # =================================================

            if departure_time == arrival_time:

                flash(
                    "Departure and arrival time cannot be the same.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # CHECK DUPLICATE SCHEDULE
            #
            # Same bus + same route + same date + same
            # departure time should not exist twice.
            # =================================================

            cursor.execute("""
                SELECT schedule_id
                FROM schedules
                WHERE
                    bus_id = %s
                    AND route_id = %s
                    AND travel_date = %s
                    AND departure_time = %s
                    AND schedule_id != %s
            """, (
                bus_id,
                route_id,
                travel_date,
                departure_time,
                schedule_id
            ))


            duplicate = cursor.fetchone()


            if duplicate:

                flash(
                    "Another schedule with the same bus, route, date and departure time already exists.",
                    "error"
                )

                return redirect(
                    url_for(
                        "admin.edit_schedule",
                        schedule_id=schedule_id
                    )
                )


            # =================================================
            # UPDATE DATABASE
            # =================================================

            cursor.execute("""
                UPDATE schedules

                SET
                    bus_id = %s,
                    route_id = %s,
                    travel_date = %s,
                    departure_time = %s,
                    arrival_time = %s,
                    fare = %s,
                    status = %s

                WHERE schedule_id = %s
            """, (
                bus_id,
                route_id,
                travel_date,
                departure_time,
                arrival_time,
                fare,
                status,
                schedule_id
            ))


            conn.commit()


            # =================================================
            # SUCCESS MESSAGE
            # =================================================

            flash(
                "Schedule updated successfully.",
                "success"
            )


            return redirect(
                url_for("admin.schedules")
            )


        # ====================================================
        # GET BUS LIST
        # ====================================================

        cursor.execute("""
            SELECT
                bus_id,
                bus_name,
                bus_number,
                bus_type,
                status
            FROM buses

            ORDER BY bus_name ASC
        """)

        buses = cursor.fetchall()


        # ====================================================
        # GET ROUTE LIST
        # ====================================================

        cursor.execute("""
            SELECT
                route_id,
                source,
                destination,
                distance_km,
                status

            FROM routes

            ORDER BY source ASC, destination ASC
        """)

        routes = cursor.fetchall()


        # ====================================================
        # SHOW EDIT PAGE
        # ====================================================

        return render_template(
            "admin/edit_schedule.html",

            schedule=schedule,

            buses=buses,

            routes=routes
        )


    except Exception as e:

        conn.rollback()


        print(
            "EDIT SCHEDULE ERROR:",
            repr(e)
        )


        flash(
            "Unable to update schedule.",
            "error"
        )


        return redirect(
            url_for("admin.schedules")
        )


    finally:

        cursor.close()

        conn.close()


@admin_bp.get("/bookings")
def bookings():

    if not admin_required():
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                b.booking_id,
                b.user_id,
                b.schedule_id,
                b.pnr,
                b.total_amount,
                b.admin_profit,
                b.status,
                b.booked_at,

                u.full_name AS user_name,
                u.email AS user_email,

                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,

                r.source,
                r.destination,

                bu.bus_name,
                bu.bus_number,
                bu.bus_type

            FROM bookings b

            JOIN users u
                ON u.user_id = b.user_id

            JOIN schedules s
                ON s.schedule_id = b.schedule_id

            JOIN buses bu
                ON bu.bus_id = s.bus_id

            JOIN routes r
                ON r.route_id = s.route_id

            ORDER BY b.booked_at DESC
        """)

        bookings_data = cursor.fetchall()

        return render_template(
            "admin/bookings.html",
            bookings=bookings_data
        )

    except Exception as e:

            print("\n================ ADMIN BOOKINGS ERROR ================")
            print(repr(e))
            print("=======================================================\n")

            return f"""
            <div style="font-family:Arial;padding:30px;">
                <h2 style="color:red;">Admin Bookings Error</h2>
                <pre style="background:#f5f5f5;padding:20px;border-radius:10px;">
        {e}
                </pre>
            </div>
            """, 500

    finally:

        cursor.close()
        conn.close()

@admin_bp.get("/cancellations")
def cancellations():
    if not admin_required(): return redirect(url_for("admin.login"))
    conn=get_db_connection(); cursor=conn.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT c.*,b.pnr FROM cancellations c
            JOIN bookings b ON b.booking_id=c.booking_id
            ORDER BY c.cancelled_at DESC""")
        return render_template("admin/cancellations.html",cancellations=cursor.fetchall())
    finally:
        cursor.close(); conn.close()


@admin_bp.get("/refunds")
def refunds():
    if not admin_required(): return redirect(url_for("admin.login"))
    conn=get_db_connection(); cursor=conn.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT r.*,b.pnr FROM refunds r
            JOIN bookings b ON b.booking_id=r.booking_id
            ORDER BY r.refund_date DESC""")
        return render_template("admin/refunds.html",refunds=cursor.fetchall())
    finally:
        cursor.close(); conn.close()

@admin_bp.get("/revenue")
def revenue():
    if not admin_required(): return redirect(url_for("admin.login"))
    conn=get_db_connection(); cursor=conn.cursor(dictionary=True)
    try:
        cursor.execute("""SELECT
            COALESCE(SUM(total_amount),0) gross_revenue,
            COALESCE(SUM(admin_profit),0) admin_profit,
            COUNT(*) successful_bookings
            FROM bookings WHERE status='CONFIRMED'""")
        data=cursor.fetchone()
        cursor.execute("SELECT COALESCE(SUM(refund_amount),0) total_refunds FROM refunds")
        data["total_refunds"]=cursor.fetchone()["total_refunds"]
        return render_template("admin/revenue.html",data=data,chart_html=None)
    finally:
        cursor.close(); conn.close()

@admin_bp.route("/users")
def users():
    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if search:
            search_value = f"%{search}%"

            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                WHERE
                    full_name LIKE %s
                    OR email LIKE %s
                    OR phone LIKE %s
                ORDER BY user_id DESC
            """, (
                search_value,
                search_value,
                search_value
            ))
        else:
            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                ORDER BY user_id DESC
            """)

        users = cursor.fetchall()

        cursor.execute("""
            SELECT COUNT(*) AS total_users
            FROM users
        """)

        total_users = cursor.fetchone()["total_users"]

        return render_template(
            "admin/users.html",
            users=users,
            total_users=total_users,
            search=search
        )

    except Exception as e:
        print("ADMIN USERS ERROR:", repr(e))
        flash("Unable to load users.", "error")
        return redirect(url_for("admin.dashboard"))

    finally:
        cursor.close()
        conn.close()

@admin_bp.route("/users/report/csv")
def users_report_csv():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        if search:

            search_value = f"%{search}%"

            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                WHERE
                    full_name LIKE %s
                    OR email LIKE %s
                    OR phone LIKE %s
                ORDER BY user_id DESC
            """, (
                search_value,
                search_value,
                search_value
            ))

        else:

            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                ORDER BY user_id DESC
            """)

        users = cursor.fetchall()

        output = io.StringIO()

        writer = csv.writer(output)

        # Report title
        writer.writerow([
            "ONLINE BUS RESERVATION SYSTEM"
        ])

        writer.writerow([
            "Users Management Report"
        ])

        if search:
            writer.writerow([
                "Search Filter:",
                search
            ])

        writer.writerow([])

        # Column headings
        writer.writerow([
            "User ID",
            "Full Name",
            "Email",
            "Phone",
            "Registered Date",
            "Status"
        ])

        # Data
        for user in users:

            registered_date = ""

            if user["created_at"]:
                registered_date = user["created_at"].strftime(
                    "%d-%m-%Y %H:%M:%S"
                )

            writer.writerow([
                user["user_id"],
                user["full_name"],
                user["email"],
                user["phone"] or "Not Provided",
                registered_date,
                "Active"
            ])

        response = Response(
            output.getvalue(),
            mimetype="text/csv"
        )

        response.headers["Content-Disposition"] = (
            "attachment; filename=users_report.csv"
        )

        return response

    except Exception as e:

        print("USERS CSV REPORT ERROR:", repr(e))

        flash(
            "Unable to generate users report.",
            "error"
        )

        return redirect(url_for("admin.users"))

    finally:

        cursor.close()
        conn.close()

@admin_bp.route("/users/report/excel")
def users_report_excel():

    if not admin_required():
        flash("Please login as admin first.", "error")
        return redirect(url_for("admin.login"))

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        if search:

            search_value = f"%{search}%"

            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                WHERE
                    full_name LIKE %s
                    OR email LIKE %s
                    OR phone LIKE %s
                ORDER BY user_id DESC
            """, (
                search_value,
                search_value,
                search_value
            ))

        else:

            cursor.execute("""
                SELECT
                    user_id,
                    full_name,
                    email,
                    phone,
                    created_at
                FROM users
                ORDER BY user_id DESC
            """)

        users = cursor.fetchall()

        report_data = []

        for user in users:

            report_data.append({
                "User ID": user["user_id"],
                "Full Name": user["full_name"],
                "Email": user["email"],
                "Phone": user["phone"] or "Not Provided",
                "Registered Date":
                    user["created_at"].strftime("%d-%m-%Y %H:%M:%S")
                    if user["created_at"]
                    else "",
                "Status": "Active"
            })

        df = pd.DataFrame(report_data)

        output = io.BytesIO()

        with pd.ExcelWriter(
            output,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                index=False,
                sheet_name="Users Report"
            )

        output.seek(0)

        response = Response(
            output.getvalue(),
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

        response.headers["Content-Disposition"] = (
            "attachment; filename=users_report.xlsx"
        )

        return response

    except Exception as e:

        print("USERS EXCEL REPORT ERROR:", repr(e))

        flash(
            "Unable to generate Excel report.",
            "error"
        )

        return redirect(url_for("admin.users"))

    finally:

        cursor.close()
        conn.close()

# ============================================================
# ADMIN PAYMENTS
# ============================================================

@admin_bp.get("/payments")
def payments():

    if not admin_required():
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                p.payment_id,
                p.booking_id,
                p.amount,
                p.payment_method,
                p.payment_status,
                p.transaction_ref,
                p.paid_at,

                b.pnr,

                u.full_name AS user_name,
                u.email AS user_email

            FROM payments p

            JOIN bookings b
                ON b.booking_id = p.booking_id

            JOIN users u
                ON u.user_id = b.user_id

            ORDER BY p.paid_at DESC
        """)

        payments_data = cursor.fetchall()

        return render_template(
            "admin/payments.html",
            payments=payments_data
        )

    except Exception as e:

        print("\n================ ADMIN PAYMENTS ERROR ================")
        print(repr(e))
        print("========================================================\n")

        return f"""
        <div style="font-family:Arial;padding:30px;">
            <h2 style="color:red;">Admin Payments Error</h2>
            <pre style="
                background:#f5f5f5;
                padding:20px;
                border-radius:10px;
                font-size:15px;
                white-space:pre-wrap;
            ">{e}</pre>
        </div>
        """, 500

    finally:

        cursor.close()
        conn.close()

# ============================================================
# ADMIN ANALYTICS
# ============================================================

@admin_bp.get("/analytics")
def analytics():

    if not admin_required():
        return redirect(url_for("admin.login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # TOTAL USERS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT COUNT(*) AS total_users
            FROM users
        """)
        total_users = cursor.fetchone()["total_users"]


        # ----------------------------------------------------
        # BOOKING COUNTS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                COUNT(*) AS total_bookings,
                SUM(CASE WHEN status = 'CONFIRMED' THEN 1 ELSE 0 END)
                    AS confirmed_bookings,
                SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END)
                    AS cancelled_bookings
            FROM bookings
        """)

        booking_data = cursor.fetchone()

        total_bookings = booking_data["total_bookings"] or 0
        confirmed_bookings = booking_data["confirmed_bookings"] or 0
        cancelled_bookings = booking_data["cancelled_bookings"] or 0


        # ----------------------------------------------------
        # COMPLETED JOURNEYS
        # A booking is counted when its schedule is Complete.
        # ----------------------------------------------------

        cursor.execute("""
            SELECT COUNT(*) AS completed_bookings
            FROM bookings b
            INNER JOIN schedules s
                ON s.schedule_id = b.schedule_id
            WHERE s.status = 'Complete'
              AND b.status = 'CONFIRMED'
        """)

        completed_bookings = cursor.fetchone()["completed_bookings"] or 0


        # ----------------------------------------------------
        # REVENUE AND ADMIN PROFIT
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                COALESCE(SUM(total_amount), 0) AS gross_revenue,
                COALESCE(SUM(admin_profit), 0) AS admin_profit
            FROM bookings
            WHERE status = 'CONFIRMED'
        """)

        revenue_data = cursor.fetchone()


        # ----------------------------------------------------
        # REFUNDS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                COALESCE(SUM(refund_amount), 0) AS total_refunds
            FROM refunds
        """)

        total_refunds = cursor.fetchone()["total_refunds"] or 0


        # ----------------------------------------------------
        # POPULAR ROUTES
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                CONCAT(r.source, ' → ', r.destination) AS route_name,
                COUNT(b.booking_id) AS booking_count,
                COALESCE(SUM(b.total_amount), 0) AS route_revenue
            FROM bookings b
            INNER JOIN schedules s
                ON s.schedule_id = b.schedule_id
            INNER JOIN routes r
                ON r.route_id = s.route_id
            WHERE b.status = 'CONFIRMED'
            GROUP BY r.route_id, r.source, r.destination
            ORDER BY booking_count DESC
            LIMIT 10
        """)

        popular_routes = cursor.fetchall()


        # ----------------------------------------------------
        # DAILY BOOKINGS — LAST 7 DAYS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                DATE(booked_at) AS booking_date,
                COUNT(*) AS booking_count
            FROM bookings
            WHERE booked_at >= CURDATE() - INTERVAL 6 DAY
            GROUP BY DATE(booked_at)
            ORDER BY booking_date ASC
        """)

        daily_bookings = cursor.fetchall()


        # ----------------------------------------------------
        # PAYMENT METHODS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                payment_method,
                COUNT(*) AS payment_count
            FROM payments
            WHERE payment_status = 'SUCCESS'
            GROUP BY payment_method
            ORDER BY payment_count DESC
        """)

        payment_methods = cursor.fetchall()


        # ----------------------------------------------------
        # CALCULATE NET REVENUE
        # ----------------------------------------------------

        gross_revenue = float(revenue_data["gross_revenue"] or 0)
        admin_profit = float(revenue_data["admin_profit"] or 0)
        total_refunds = float(total_refunds)

        net_revenue = round(gross_revenue - total_refunds, 2)


        # ----------------------------------------------------
        # SEND DATA TO HTML
        # ----------------------------------------------------

        analytics_data = {
            "total_users": total_users,
            "total_bookings": total_bookings,
            "confirmed_bookings": confirmed_bookings,
            "completed_bookings": completed_bookings,
            "cancelled_bookings": cancelled_bookings,
            "gross_revenue": gross_revenue,
            "admin_profit": admin_profit,
            "total_refunds": total_refunds,
            "net_revenue": net_revenue,
            "popular_routes": popular_routes,
            "daily_bookings": daily_bookings,
            "payment_methods": payment_methods
        }

        return render_template(
            "admin/analytics.html",
            data=analytics_data
        )

    except Exception as e:

        print("ADMIN ANALYTICS ERROR:", repr(e))

        flash("Unable to load analytics.", "error")

        return redirect(url_for("admin.dashboard"))

    finally:
        cursor.close()
        conn.close()

@admin_bp.post("/payments/refund")
def process_payment_refund():

    if not admin_required():
        return jsonify({
            "success": False,
            "message": "Unauthorized"
        }), 403

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        data = request.get_json()

        payment_id = data.get("payment_id")

        if not payment_id:
            return jsonify({
                "success": False,
                "message": "Payment ID is required."
            }), 400

        # ------------------------------------------------
        # GET PAYMENT + BOOKING DETAILS
        # ------------------------------------------------

        cursor.execute("""
            SELECT
                p.payment_id,
                p.booking_id,
                p.amount,
                p.payment_status,

                b.pnr,
                b.user_id,
                b.schedule_id,
                b.status AS booking_status,

                s.travel_date,
                s.departure_time

            FROM payments p

            JOIN bookings b
                ON b.booking_id = p.booking_id

            JOIN schedules s
                ON s.schedule_id = b.schedule_id

            WHERE p.payment_id = %s

            FOR UPDATE
        """, (payment_id,))

        payment = cursor.fetchone()

        if not payment:
            return jsonify({
                "success": False,
                "message": "Payment not found."
            }), 404

        # ------------------------------------------------
        # ALREADY REFUNDED CHECK
        # ------------------------------------------------

        if payment["payment_status"] == "REFUNDED":

            return jsonify({
                "success": False,
                "message": "This payment has already been refunded."
            }), 400

        # ------------------------------------------------
        # ONLY SUCCESSFUL PAYMENT CAN BE REFUNDED
        # ------------------------------------------------

        if payment["payment_status"] != "SUCCESS":

            return jsonify({
                "success": False,
                "message": "Only successful payments can be refunded."
            }), 400

        # ------------------------------------------------
        # CALCULATE REFUND
        # Same cancellation policy
        # ------------------------------------------------

        from datetime import datetime, timedelta

        travel_date = payment["travel_date"]
        departure_time = payment["departure_time"]

        # MySQL TIME can come as timedelta
        if isinstance(departure_time, timedelta):

            total_seconds = int(
                departure_time.total_seconds()
            )

            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60

            departure_time = datetime.strptime(
                f"{hours:02d}:{minutes:02d}:{seconds:02d}",
                "%H:%M:%S"
            ).time()

        journey_datetime = datetime.combine(
            travel_date,
            departure_time
        )

        now = datetime.now()

        hours_before = (
            journey_datetime - now
        ).total_seconds() / 3600

        original_amount = float(payment["amount"])

        # ------------------------------------------------
        # REFUND POLICY
        # ------------------------------------------------

        if hours_before > 48:
            cancellation_percent = 10

        elif hours_before >= 24:
            cancellation_percent = 25

        elif hours_before >= 12:
            cancellation_percent = 50

        elif hours_before > 0:
            cancellation_percent = 75

        else:

            return jsonify({
                "success": False,
                "message": "Refund is not allowed after the journey has started."
            }), 400

        cancellation_charge = round(
            original_amount * cancellation_percent / 100,
            2
        )

        refund_amount = round(
            original_amount - cancellation_charge,
            2
        )

        # ------------------------------------------------
        # UPDATE PAYMENT
        # ------------------------------------------------

        cursor.execute("""
            UPDATE payments
            SET payment_status = 'REFUNDED'
            WHERE payment_id = %s
        """, (payment_id,))

        # ------------------------------------------------
        # UPDATE BOOKING
        # ------------------------------------------------

        cursor.execute("""
            UPDATE bookings
            SET status = 'CANCELLED'
            WHERE booking_id = %s
        """, (payment["booking_id"],))

        # ------------------------------------------------
        # INSERT CANCELLATION
        # ------------------------------------------------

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
            ON DUPLICATE KEY UPDATE
                cancellation_percent = VALUES(cancellation_percent),
                cancellation_charge = VALUES(cancellation_charge),
                refund_amount = VALUES(refund_amount),
                cancelled_at = NOW()
        """, (
            payment["booking_id"],
            cancellation_percent,
            cancellation_charge,
            refund_amount
        ))

        # ------------------------------------------------
        # INSERT / UPDATE REFUND RECORD
        # ------------------------------------------------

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
            VALUES (%s, %s, 0, %s, %s, 'PROCESSED', NOW())
            ON DUPLICATE KEY UPDATE
                original_amount = VALUES(original_amount),
                cancellation_charge = VALUES(cancellation_charge),
                refund_amount = VALUES(refund_amount),
                status = 'PROCESSED',
                refund_date = NOW()
        """, (
            payment["booking_id"],
            original_amount,
            cancellation_charge,
            refund_amount
        ))

        # ------------------------------------------------
        # COMMIT
        # ------------------------------------------------

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Refund processed successfully.",
            "refund_amount": f"{refund_amount:.2f}",
            "cancellation_charge": f"{cancellation_charge:.2f}",
            "pnr": payment["pnr"]
        })

    except Exception as e:

        conn.rollback()

        print(
            "\n========== ADMIN REFUND ERROR =========="
        )
        print(repr(e))
        print(
            "========================================\n"
        )

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:

        cursor.close()
        conn.close()


@admin_bp.post("/refunds/update-status")
def update_refund_status():

    if not admin_required():
        return jsonify({
            "success": False,
            "message": "Unauthorized"
        }), 403

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # Read JSON sent by JavaScript
        data = request.get_json(silent=True) or {}

        booking_id = data.get("booking_id")
        new_status = str(data.get("status", "")).strip().upper()

        allowed_statuses = {
            "PENDING",
            "PROCESSING",
            "PROCESSED",
            "FAILED"
        }

        if not booking_id:
            return jsonify({
                "success": False,
                "message": "Booking ID is required."
            }), 400

        try:
            booking_id = int(booking_id)
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "message": "Invalid booking ID."
            }), 400

        if new_status not in allowed_statuses:
            return jsonify({
                "success": False,
                "message": "Invalid refund status."
            }), 400

        # Confirm the refund record exists
        cursor.execute("""
            SELECT booking_id
            FROM refunds
            WHERE booking_id = %s
        """, (booking_id,))

        refund = cursor.fetchone()

        if not refund:
            return jsonify({
                "success": False,
                "message": "Refund record not found."
            }), 404

        # Update the shared database record
        cursor.execute("""
            UPDATE refunds
            SET status = %s
            WHERE booking_id = %s
        """, (new_status, booking_id))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Refund status updated successfully.",
            "booking_id": booking_id,
            "status": new_status
        }), 200

    except Exception as e:
        conn.rollback()
        print("REFUND STATUS ERROR:", repr(e))

        return jsonify({
            "success": False,
            "message": "Unable to update refund status."
        }), 500

    finally:
        cursor.close()
        conn.close()
