from datetime import date, timedelta
import mysql.connector

from config import Config


BUSES = [
    ("Shivneri Express", "MH12AB1001", "AC Seater", 40),
    ("Neeta Travels", "MH12CD2002", "AC Sleeper", 36),
    ("VRL Travels", "MH12EF3003", "AC Seater", 40),
    ("Sahyadri Bus Service", "MH12GH4004", "Non-AC Seater", 45),
    ("Maharashtra Express", "MH12JK5005", "AC Sleeper", 36),
]

ROUTES = [
    ("Pune", "Mumbai", 150.00),
    ("Pune", "Satara", 120.00),
    ("Mumbai", "Pune", 150.00),
    ("Kolhapur", "Pune", 250.00),
    ("Pune", "Kolhapur", 250.00),
]

# Bus index used for each route
ROUTE_BUS_INDEX = {
    ("Pune", "Mumbai"): 0,
    ("Pune", "Satara"): 1,
    ("Mumbai", "Pune"): 2,
    ("Kolhapur", "Pune"): 3,
    ("Pune", "Kolhapur"): 4,
}

# Departure and arrival times
ROUTE_TIMES = {
    ("Pune", "Mumbai"): ("07:00:00", "11:30:00"),
    ("Pune", "Satara"): ("08:00:00", "11:00:00"),
    ("Mumbai", "Pune"): ("08:00:00", "12:30:00"),
    ("Kolhapur", "Pune"): ("06:30:00", "12:00:00"),
    ("Pune", "Kolhapur"): ("14:00:00", "19:30:00"),
}


def get_connection():
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DATABASE
    )


def seed_data():

    print("\n======================================")
    print(" ONLINE BUS RESERVATION")
    print(" SEED DATA")
    print("======================================\n")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # -------------------------------------------------
        # 1. BUSES
        # -------------------------------------------------

        print("Checking buses...")

        bus_ids = {}

        for bus_name, bus_number, bus_type, total_seats in BUSES:

            cursor.execute(
                """
                SELECT bus_id, total_seats
                FROM buses
                WHERE bus_number = %s
                LIMIT 1
                """,
                (bus_number,)
            )

            existing = cursor.fetchone()

            if existing:
                bus_ids[bus_number] = {
                    "bus_id": existing["bus_id"],
                    "total_seats": existing["total_seats"]
                }

                print(f"✓ Bus already exists: {bus_name}")

            else:
                cursor.execute(
                    """
                    INSERT INTO buses
                    (bus_name, bus_number, bus_type, total_seats)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (bus_name, bus_number, bus_type, total_seats)
                )

                bus_ids[bus_number] = {
                    "bus_id": cursor.lastrowid,
                    "total_seats": total_seats
                }

                print(f"✓ Bus inserted: {bus_name}")

        conn.commit()

        # -------------------------------------------------
        # 2. ROUTES
        # -------------------------------------------------

        print("\nChecking routes...")

        route_ids = {}

        for source, destination, distance_km in ROUTES:

            cursor.execute(
                """
                SELECT route_id
                FROM routes
                WHERE source = %s
                  AND destination = %s
                LIMIT 1
                """,
                (source, destination)
            )

            existing = cursor.fetchone()

            if existing:

                route_ids[(source, destination)] = existing["route_id"]

                print(
                    f"✓ Route already exists: "
                    f"{source} → {destination}"
                )

            else:

                cursor.execute(
                    """
                    INSERT INTO routes
                    (source, destination, distance_km, status)
                    VALUES (%s, %s, %s, 'ACTIVE')
                    """,
                    (source, destination, distance_km)
                )

                route_ids[(source, destination)] = cursor.lastrowid

                print(
                    f"✓ Route inserted: "
                    f"{source} → {destination}"
                )

        conn.commit()

        # -------------------------------------------------
        # 3. SCHEDULES
        # -------------------------------------------------

        print("\nCreating schedules...")

        start_date = date.today() + timedelta(days=1)

        schedules_created = 0
        seats_created = 0

        for day_offset in range(30):

            travel_date = start_date + timedelta(days=day_offset)

            for source, destination, fare in ROUTES:

                route_key = (source, destination)

                route_id = route_ids[route_key]

                bus_index = ROUTE_BUS_INDEX[route_key]

                bus_number = BUSES[bus_index][1]

                bus_id = bus_ids[bus_number]["bus_id"]

                total_seats = bus_ids[bus_number]["total_seats"]

                departure_time, arrival_time = ROUTE_TIMES[route_key]

                # Check if schedule already exists
                cursor.execute(
                    """
                    SELECT schedule_id
                    FROM schedules
                    WHERE bus_id = %s
                      AND route_id = %s
                      AND travel_date = %s
                    LIMIT 1
                    """,
                    (
                        bus_id,
                        route_id,
                        travel_date
                    )
                )

                existing_schedule = cursor.fetchone()

                if existing_schedule:

                    schedule_id = existing_schedule["schedule_id"]

                    print(
                        f"✓ Schedule exists: "
                        f"{travel_date} "
                        f"{source} → {destination}"
                    )

                else:

                    cursor.execute(
                        """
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
                        (%s, %s, %s, %s, %s, %s, 'ACTIVE')
                        """,
                        (
                            bus_id,
                            route_id,
                            travel_date,
                            departure_time,
                            arrival_time,
                            fare
                        )
                    )

                    schedule_id = cursor.lastrowid

                    schedules_created += 1

                    print(
                        f"✓ Schedule created: "
                        f"{travel_date} "
                        f"{source} → {destination}"
                    )

                # -------------------------------------------------
                # 4. SEATS
                # -------------------------------------------------

                cursor.execute(
                    """
                    SELECT COUNT(*) AS seat_count
                    FROM seats
                    WHERE schedule_id = %s
                    """,
                    (schedule_id,)
                )

                seat_count = cursor.fetchone()["seat_count"]

                if seat_count == 0:

                    for seat_number in range(1, total_seats + 1):

                        cursor.execute(
                            """
                            INSERT INTO seats
                            (
                                schedule_id,
                                seat_number,
                                status
                            )
                            VALUES
                            (%s, %s, 'AVAILABLE')
                            """,
                            (
                                schedule_id,
                                str(seat_number)
                            )
                        )

                        seats_created += 1

        conn.commit()

        print("\n======================================")
        print(" SEEDING COMPLETED SUCCESSFULLY")
        print("======================================")

        print(f"\n✓ Buses available")
        print(f"✓ Routes available")
        print(f"✓ New schedules created: {schedules_created}")
        print(f"✓ New seats created: {seats_created}")

        # -------------------------------------------------
        # FINAL COUNTS
        # -------------------------------------------------

        cursor.execute("SELECT COUNT(*) AS total FROM buses")
        total_buses = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM routes")
        total_routes = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM schedules")
        total_schedules = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM seats")
        total_seats = cursor.fetchone()["total"]

        print("\nDATABASE TOTALS")
        print("--------------------------------------")
        print(f"Buses      : {total_buses}")
        print(f"Routes     : {total_routes}")
        print(f"Schedules  : {total_schedules}")
        print(f"Seats      : {total_seats}")
        print("--------------------------------------")

    except Exception as e:

        conn.rollback()

        print("\n❌ ERROR:")
        print(e)

        raise

    finally:

        cursor.close()
        conn.close()


if __name__ == "__main__":
    seed_data()