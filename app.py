
import os
from datetime import datetime

from flask import Flask, render_template

from config import Config
from database.db import get_db_connection
from extensions import mail

from routes.auth import auth_bp
from routes.booking import booking_bp
from routes.user import user_bp
from routes.admin import admin_bp


app = Flask(__name__)

# =====================================
# LOAD CONFIGURATION
# =====================================
app.config.from_object(Config)

# =====================================
# INITIALIZE EMAIL
# =====================================
mail.init_app(app)

# =====================================
# REGISTER BLUEPRINTS
# =====================================
app.register_blueprint(auth_bp, url_prefix="/auth")
app.register_blueprint(booking_bp, url_prefix="/booking")
app.register_blueprint(user_bp, url_prefix="/user")
app.register_blueprint(admin_bp, url_prefix="/admin")


# =====================================
# GLOBAL TEMPLATE VARIABLES
# =====================================
@app.context_processor
def inject_globals():
    return {
        "current_year": datetime.now().year
    }


# =====================================
# HOME PAGE
# =====================================
@app.route("/")
def index():
    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.schedule_id,
                s.travel_date,
                s.departure_time,
                s.arrival_time,
                s.fare,

                b.bus_name,
                b.bus_number,
                b.bus_type,

                r.source,
                r.destination

            FROM schedules s

            JOIN buses b
                ON s.bus_id = b.bus_id

            JOIN routes r
                ON s.route_id = r.route_id

            WHERE s.status = 'ACTIVE'
              AND b.status = 'ACTIVE'
              AND r.status = 'ACTIVE'

            ORDER BY s.travel_date, s.departure_time

            LIMIT 6
        """)

        buses = cursor.fetchall()

        return render_template(
            "index.html",
            buses=buses
        )

    except Exception as e:
        app.logger.exception("HOME PAGE ERROR")
        return render_template(
            "index.html",
            buses=[]
        )

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =====================================
# TEMPLATE PATH INFORMATION
# =====================================
print("TEMPLATE FOLDER:", app.template_folder)
print(
    "FULL TEMPLATE PATH:",
    os.path.abspath(app.template_folder)
)


# =====================================
# RUN APPLICATION
# =====================================
if __name__ == "__main__":
    app.run(debug=True)
