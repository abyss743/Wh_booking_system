-- Student Name: Ivan Tamrakar
-- Module: UFCFES-30-1 Web Development and Databases
-- Complete Database Schema and Seed Data for World Hotels Booking System

-- 1. Select the database
USE wh_booking;

-- 2. Temporarily disable foreign key checks to allow clean table drops
SET FOREIGN_KEY_CHECKS = 0;

-- Drop tables in reverse order of dependencies
DROP TABLE IF EXISTS RoomTypeFeatures;
DROP TABLE IF EXISTS Features;
DROP TABLE IF EXISTS Currencies;
DROP TABLE IF EXISTS BookingRooms;
DROP TABLE IF EXISTS Bookings;
DROP TABLE IF EXISTS Rooms;
DROP TABLE IF EXISTS SeasonalRates;
DROP TABLE IF EXISTS RoomTypes;
DROP TABLE IF EXISTS Cities;
DROP TABLE IF EXISTS Users;

SET FOREIGN_KEY_CHECKS = 1;

-- ==========================================
-- TABLE CREATION
-- ==========================================

-- 1. Users Table
CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL, 
    email VARCHAR(100) UNIQUE NOT NULL,
    role VARCHAR(20) DEFAULT 'standard', 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Cities Table
CREATE TABLE Cities (
    city_id INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(50) UNIQUE NOT NULL,
    total_capacity INT NOT NULL
);

-- 3. RoomTypes Table
CREATE TABLE RoomTypes (
    type_id INT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL, 
    max_guests INT NOT NULL,
    price_multiplier DECIMAL(3,2) NOT NULL 
);

-- 4. SeasonalRates Table
CREATE TABLE SeasonalRates (
    rate_id INT AUTO_INCREMENT PRIMARY KEY,
    city_id INT,
    season_type VARCHAR(20) NOT NULL, 
    standard_rate DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (city_id) REFERENCES Cities(city_id) ON DELETE CASCADE
);

-- 5. Rooms Table
CREATE TABLE Rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    city_id INT,
    type_id INT,
    room_number VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'available', 
    FOREIGN KEY (city_id) REFERENCES Cities(city_id) ON DELETE CASCADE,
    FOREIGN KEY (type_id) REFERENCES RoomTypes(type_id) ON DELETE CASCADE
);

-- 6. Bookings Table (Includes booking_reference added in Day 5)
CREATE TABLE Bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_reference VARCHAR(20),
    user_id INT,
    city_id INT,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL,
    num_guests INT NOT NULL,
    base_price DECIMAL(10,2) NOT NULL,
    discount_percent DECIMAL(5,2) DEFAULT 0.00,
    total_price DECIMAL(10,2) NOT NULL,
    cancellation_fee_percent DECIMAL(5,2) DEFAULT 0.00,
    status VARCHAR(20) DEFAULT 'confirmed', 
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (city_id) REFERENCES Cities(city_id) ON DELETE CASCADE
);

-- 7. BookingRooms Table (Many-to-Many)
CREATE TABLE BookingRooms (
    booking_id INT,
    room_id INT,
    PRIMARY KEY (booking_id, room_id),
    FOREIGN KEY (booking_id) REFERENCES Bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES Rooms(room_id) ON DELETE CASCADE
);

-- 8. Currencies Table (Added Day 6)
CREATE TABLE Currencies (
    code VARCHAR(3) PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    symbol VARCHAR(5) NOT NULL,
    rate DECIMAL(10,4) NOT NULL
);

-- 9. Features Table (Added Day 6 for 3NF compliance)
CREATE TABLE Features (
    feature_id INT AUTO_INCREMENT PRIMARY KEY,
    feature_name VARCHAR(50) NOT NULL UNIQUE,
    icon VARCHAR(10) NOT NULL
);

-- 10. RoomTypeFeatures Table (Junction table for 3NF)
CREATE TABLE RoomTypeFeatures (
    type_id INT,
    feature_id INT,
    PRIMARY KEY (type_id, feature_id),
    FOREIGN KEY (type_id) REFERENCES RoomTypes(type_id) ON DELETE CASCADE,
    FOREIGN KEY (feature_id) REFERENCES Features(feature_id) ON DELETE CASCADE
);

-- ==========================================
-- SEED DATA
-- ==========================================

-- Insert Room Types
INSERT INTO RoomTypes (type_name, max_guests, price_multiplier) VALUES 
('Standard', 1, 1.00), 
('Double', 2, 1.20), 
('Family', 4, 1.50);

-- Insert Cities and Capacities (from Case Study Table 1)
INSERT INTO Cities (city_name, total_capacity) VALUES 
('Aberdeen', 90), ('Belfast', 80), ('Birmingham', 110), ('Bristol', 100), 
('Cardiff', 90), ('Edinburgh', 120), ('Glasgow', 140), ('London', 160), 
('Manchester', 150), ('New Castle', 90), ('Norwich', 90), ('Nottingham', 110), 
('Oxford', 90), ('Plymouth', 80), ('Swansea', 70), ('Bournemouth', 90), ('Kent', 100);

-- Insert Seasonal Rates (Standard Room Rates)
INSERT INTO SeasonalRates (city_id, season_type, standard_rate) VALUES 
(1, 'peak', 140.00), (1, 'off-peak', 70.00),
(2, 'peak', 130.00), (2, 'off-peak', 70.00),
(3, 'peak', 150.00), (3, 'off-peak', 75.00),
(4, 'peak', 140.00), (4, 'off-peak', 70.00),
(5, 'peak', 130.00), (5, 'off-peak', 70.00),
(6, 'peak', 160.00), (6, 'off-peak', 80.00),
(7, 'peak', 150.00), (7, 'off-peak', 75.00),
(8, 'peak', 200.00), (8, 'off-peak', 100.00),
(9, 'peak', 180.00), (9, 'off-peak', 90.00),
(10, 'peak', 120.00), (10, 'off-peak', 70.00),
(11, 'peak', 130.00), (11, 'off-peak', 70.00),
(12, 'peak', 130.00), (12, 'off-peak', 70.00),
(13, 'peak', 180.00), (13, 'off-peak', 90.00),
(14, 'peak', 180.00), (14, 'off-peak', 90.00),
(15, 'peak', 130.00), (15, 'off-peak', 70.00),
(16, 'peak', 130.00), (16, 'off-peak', 70.00),
(17, 'peak', 140.00), (17, 'off-peak', 80.00);

-- Insert Default Admin User (Password: 'admin123' - hashed in Flask later)
INSERT INTO Users (username, password_hash, email, role) VALUES 
('admin', 'placeholder_hash', 'admin@wh.com', 'admin');

-- Insert Currencies
INSERT INTO Currencies (code, name, symbol, rate) VALUES
('GBP', 'British Pound', '£', 1.0000),
('USD', 'US Dollar', '$', 1.2700),
('EUR', 'Euro', '€', 1.1700);

-- Insert Features
INSERT INTO Features (feature_name, icon) VALUES
('Free Wi-Fi', '📶'), 
('Mini-bar', '🍸'), 
('Flat-Screen TV', '📺'),
('Breakfast Option', '🍳'), 
('Room Service', '🛎️');

-- Insert RoomTypeFeatures (Mapping features to room types for 3NF)
INSERT INTO RoomTypeFeatures (type_id, feature_id) VALUES
(1,1), (1,3),             -- Standard: Wifi, TV
(2,1), (2,2), (2,3),      -- Double: Wifi, Mini-bar, TV
(3,1), (3,3), (3,4), (3,5); -- Family: Wifi, TV, Breakfast, Room Service