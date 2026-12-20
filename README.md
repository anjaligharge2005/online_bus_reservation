# 🚌 Online Bus Reservation System

🌐 **Live Demo:** [Click Here to Visit Website](https://online-bus-reservation.onrender.com)
A web-based Online Bus Reservation System developed using **Python Flask, MySQL, HTML, CSS, and JavaScript**. The application allows users to search for buses, select seats, book tickets, make demo payments, and manage their reservations. It also provides an admin panel to manage and monitor the reservation system.

## 🚀 Project Overview

The Online Bus Reservation System simplifies the bus ticket booking process through a user-friendly web application. It provides separate interfaces for users and administrators, making reservation management easier and more efficient.

## ✨ Key Features

### 👤 User Module
- User registration and login.
- Search buses by source, destination, and travel date.
- View available buses and seat layouts.
- Select seats and enter passenger details.
- Complete bookings using simulated payment options.
- View booking history and reservation details.
- Cancel bookings with applicable refund rules.
- Booking and cancellation email notifications.

### 🔐 Admin Module
- Secure admin login.
- Admin dashboard with booking analytics.
- Manage bus and reservation information.
- Monitor users and booking records.
- View revenue and profit information.
- Three predefined admin accounts; no public admin registration.

### 💳 Booking & Payment
- Seat availability management.
- Booking confirmation and PNR details.
- Demo payment methods: Card, UPI, Net Banking, and Cash.
- Cancellation and refund calculation based on cancellation time.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| MySQL | Database management |
| HTML5 | Web page structure |
| CSS3 | Styling and responsive design |
| JavaScript | Frontend interactions |
| Jinja2 | Dynamic HTML templates |
| Flask-Mail | Email notifications |

## 📁 Project Structure

```text
online_bus_reservation/
│
├── database/
├── routes/
├── services/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── templates/
├── tests/
│
├── app.py
├── config.py
├── extensions.py
├── schema.sql
├── seed_admins.py
├── seed_data.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/anjaligharge2005/online_bus_reservation.git
```

### 2. Open Project Folder

```bash
cd online_bus_reservation
```

### 3. Create Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure MySQL Database

- Start your MySQL server.
- Create the database named `online_bus_reservation`.
- Import the `schema.sql` file.
- Configure database credentials in your `.env` file.

### 6. Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

Add your own values for:

- SECRET_KEY
- MYSQL_HOST
- MYSQL_PORT
- MYSQL_USER
- MYSQL_PASSWORD
- MYSQL_DATABASE
- MAIL_USERNAME
- MAIL_PASSWORD
- MAIL_DEFAULT_SENDER
- PROJECT_PARTNER_EMAILS
- ADMIN_1_EMAIL and ADMIN_1_PASSWORD
- ADMIN_2_EMAIL and ADMIN_2_PASSWORD
- ADMIN_3_EMAIL and ADMIN_3_PASSWORD

**Important:** Never upload your actual `.env` file, passwords, or secret keys to GitHub.

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 💰 Business Logic

- Admin profit percentage: 5%.
- Cancellation refunds are calculated according to the booking cancellation policy.
- Payment is simulated for demonstration purposes; no real payment gateway is integrated.

## 🔮 Future Enhancements

- Integration with a real payment gateway.
- Live bus GPS tracking.
- SMS and WhatsApp notifications.
- PDF ticket generation.
- Mobile application.
- AI-based travel recommendations.

## 👩‍💻 Developer

**Anjali Annaso Gharge**

MCA Student | Python Developer

GitHub: [@anjaligharge2005](https://github.com/anjaligharge2005)

## 📌 Project Information

**Project Name:** Online Bus Reservation System

**Backend:** Python Flask

**Database:** MySQL

**Project Type:** Academic / MCA Project

---

⭐ If you find this project interesting, consider giving the repository a star!
