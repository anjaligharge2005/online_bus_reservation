CREATE DATABASE IF NOT EXISTS online_bus_reservation;

USE online_bus_reservation;


-- ============================================
-- USERS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(15) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================
-- ADMINS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================
-- BUSES TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS buses (
    bus_id INT AUTO_INCREMENT PRIMARY KEY,
    bus_number VARCHAR(50) NOT NULL UNIQUE,
    bus_name VARCHAR(100) NOT NULL,
    bus_type VARCHAR(50) NOT NULL,
    total_seats INT NOT NULL,
    status ENUM('ACTIVE', 'INACTIVE') DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================
-- ROUTES TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS routes (
    route_id INT AUTO_INCREMENT PRIMARY KEY,
    source VARCHAR(100) NOT NULL,
    destination VARCHAR(100) NOT NULL,
    distance_km DECIMAL(10,2) DEFAULT 0,
    status ENUM('ACTIVE', 'INACTIVE') DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- ============================================
-- SCHEDULES TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS schedules (
    schedule_id INT AUTO_INCREMENT PRIMARY KEY,

    bus_id INT NOT NULL,
    route_id INT NOT NULL,

    travel_date DATE NOT NULL,
    departure_time TIME NOT NULL,
    arrival_time TIME NOT NULL,

    fare DECIMAL(10,2) NOT NULL,

    status ENUM('ACTIVE', 'INACTIVE') DEFAULT 'ACTIVE',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (bus_id)
        REFERENCES buses(bus_id)
        ON DELETE CASCADE,

    FOREIGN KEY (route_id)
        REFERENCES routes(route_id)
        ON DELETE CASCADE,

    INDEX idx_schedule_date (travel_date),
    INDEX idx_schedule_route (route_id),
    INDEX idx_schedule_bus (bus_id)
);


-- ============================================
-- SEATS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS seats (
    seat_id INT AUTO_INCREMENT PRIMARY KEY,

    schedule_id INT NOT NULL,

    seat_number VARCHAR(10) NOT NULL,

    status ENUM('AVAILABLE', 'BOOKED') DEFAULT 'AVAILABLE',

    FOREIGN KEY (schedule_id)
        REFERENCES schedules(schedule_id)
        ON DELETE CASCADE,

    UNIQUE KEY unique_schedule_seat
        (schedule_id, seat_number),

    INDEX idx_seat_schedule (schedule_id)
);


-- ============================================
-- BOOKINGS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,
    schedule_id INT NOT NULL,

    pnr VARCHAR(30) NOT NULL UNIQUE,

    total_amount DECIMAL(10,2) NOT NULL,

    admin_profit DECIMAL(10,2) DEFAULT 0,

    status ENUM(
        'CONFIRMED',
        'CANCELLED',
        'COMPLETED'
    ) DEFAULT 'CONFIRMED',

    booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    FOREIGN KEY (schedule_id)
        REFERENCES schedules(schedule_id)
        ON DELETE CASCADE,

    INDEX idx_booking_user (user_id),
    INDEX idx_booking_schedule (schedule_id),
    INDEX idx_booking_pnr (pnr)
);


-- ============================================
-- PASSENGERS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS passengers (
    passenger_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_id INT NOT NULL,
    seat_id INT NOT NULL,

    name VARCHAR(100) NOT NULL,
    age INT NOT NULL,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    phone VARCHAR(15) NOT NULL,

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,

    FOREIGN KEY (seat_id)
        REFERENCES seats(seat_id)
        ON DELETE CASCADE,

    INDEX idx_passenger_booking (booking_id)
);


-- ============================================
-- PAYMENTS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_id INT NOT NULL,

    amount DECIMAL(10,2) NOT NULL,

    payment_method ENUM(
        'CARD',
        'UPI',
        'NET_BANKING'
    ) NOT NULL,

    payment_status ENUM(
        'SUCCESS',
        'FAILED',
        'REFUNDED'
    ) DEFAULT 'SUCCESS',

    transaction_ref VARCHAR(100) NOT NULL UNIQUE,

    paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,

    INDEX idx_payment_booking (booking_id)
);


-- ============================================
-- CANCELLATIONS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS cancellations (
    cancellation_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_id INT NOT NULL,

    cancellation_percent DECIMAL(5,2) NOT NULL,

    cancellation_charge DECIMAL(10,2) NOT NULL,

    refund_amount DECIMAL(10,2) NOT NULL,

    cancelled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,

    INDEX idx_cancellation_booking (booking_id)
);


-- ============================================
-- REFUNDS TABLE
-- ============================================

CREATE TABLE IF NOT EXISTS refunds (
    refund_id INT AUTO_INCREMENT PRIMARY KEY,

    booking_id INT NOT NULL,

    original_amount DECIMAL(10,2) NOT NULL,

    admin_profit DECIMAL(10,2) NOT NULL,

    cancellation_charge DECIMAL(10,2) NOT NULL,

    refund_amount DECIMAL(10,2) NOT NULL,

    status ENUM(
        'PENDING',
        'PROCESSED',
        'FAILED'
    ) DEFAULT 'PROCESSED',

    refund_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (booking_id)
        REFERENCES bookings(booking_id)
        ON DELETE CASCADE,

    INDEX idx_refund_booking (booking_id)
);


-- ============================================
-- DATABASE CHECK
-- ============================================

SHOW TABLES;