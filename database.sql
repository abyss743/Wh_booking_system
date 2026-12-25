CREATE DATABASE IF NOT EXISTS wh_booking;
USE wh_booking;
-- Temporarily disable foreign key checks to allow clean table drops
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS BookingRooms;
DROP TABLE IF EXISTS Bookings;
DROP TABLE IF EXISTS Rooms;
DROP TABLE IF EXISTS SeasonalRates;
DROP TABLE IF EXISTS RoomTypes;
DROP TABLE IF EXISTS Cities;
DROP TABLE IF EXISTS Users;

SET FOREIGN_KEY_CHECKS = 1;

-- 1. Users Table (Handles both Standard and Admin users)
CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL, 
    email VARCHAR(100) UNIQUE NOT NULL,
    role VARCHAR(20) DEFAULT 'standard', 
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Cities Table (Represents the WH hotel locations)
CREATE TABLE Cities (
    city_id INT AUTO_INCREMENT PRIMARY KEY,
    city_name VARCHAR(50) UNIQUE NOT NULL,
    total_capacity INT NOT NULL
);

-- 3. RoomTypes Table (Standard, Double, Family)
CREATE TABLE RoomTypes (
    type_id INT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL, 
    max_guests INT NOT NULL,
    price_multiplier DECIMAL(3,2) NOT NULL 
);

-- 4. SeasonalRates Table (Handles Peak vs Off-Peak pricing)
CREATE TABLE SeasonalRates (
    rate_id INT AUTO_INCREMENT PRIMARY KEY,
    city_id INT,
    season_type VARCHAR(20) NOT NULL, 
    standard_rate DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (city_id) REFERENCES Cities(city_id) ON DELETE CASCADE
);

-- 5. Rooms Table (Individual rooms to track the 30/50/20 split and status)
CREATE TABLE Rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    city_id INT,
    type_id INT,
    room_number VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'available', 
    FOREIGN KEY (city_id) REFERENCES Cities(city_id) ON DELETE CASCADE,
    FOREIGN KEY (type_id) REFERENCES RoomTypes(type_id) ON DELETE CASCADE
);

-- 6. Bookings Table
CREATE TABLE Bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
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

-- 7. BookingRooms Table (Many-to-Many relationship between Bookings and Rooms)
CREATE TABLE BookingRooms (
    booking_id INT,
    room_id INT,
    PRIMARY KEY (booking_id, room_id),
    FOREIGN KEY (booking_id) REFERENCES Bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (room_id) REFERENCES Rooms(room_id) ON DELETE CASCADE
);

-- ==========================================
-- SEED DATA (Inserting the Case Study Data)
-- ==========================================

INSERT INTO RoomTypes (type_name, max_guests, price_multiplier) VALUES 
('Standard', 1, 1.00), ('Double', 2, 1.20), ('Family', 4, 1.50);

INSERT INTO Cities (city_name, total_capacity) VALUES 
('Aberdeen', 90), ('Belfast', 80), ('Birmingham', 110), ('Bristol', 100), 
('Cardiff', 90), ('Edinburgh', 120), ('Glasgow', 140), ('London', 160), 
('Manchester', 150), ('New Castle', 90), ('Norwich', 90), ('Nottingham', 110), 
('Oxford', 90), ('Plymouth', 80), ('Swansea', 70), ('Bournemouth', 90), ('Kent', 100);

INSERT INTO SeasonalRates (city_id, season_type, standard_rate) VALUES 
(1, 'peak', 140.00), (1, 'off-peak', 70.00), (2, 'peak', 130.00), (2, 'off-peak', 70.00),
(3, 'peak', 150.00), (3, 'off-peak', 75.00), (4, 'peak', 140.00), (4, 'off-peak', 70.00),
(5, 'peak', 130.00), (5, 'off-peak', 70.00), (6, 'peak', 160.00), (6, 'off-peak', 80.00),
(7, 'peak', 150.00), (7, 'off-peak', 75.00), (8, 'peak', 200.00), (8, 'off-peak', 100.00),
(9, 'peak', 180.00), (9, 'off-peak', 90.00), (10, 'peak', 120.00), (10, 'off-peak', 70.00),
(11, 'peak', 130.00), (11, 'off-peak', 70.00), (12, 'peak', 130.00), (12, 'off-peak', 70.00),
(13, 'peak', 180.00), (13, 'off-peak', 90.00), (14, 'peak', 180.00), (14, 'off-peak', 90.00),
(15, 'peak', 130.00), (15, 'off-peak', 70.00), (16, 'peak', 130.00), (16, 'off-peak', 70.00),
(17, 'peak', 140.00), (17, 'off-peak', 80.00);

INSERT INTO Users (username, password_hash, email, role) VALUES 
('admin', 'placeholder_hash', 'admin@wh.com', 'admin');
USE wh_booking;
UPDATE Users SET role = 'admin' WHERE username = 'admin_test';
SELECT username, role, password_hash FROM Users;
USE wh_booking;
ALTER TABLE Bookings ADD COLUMN booking_reference VARCHAR(20) AFTER booking_id;
DELETE FROM BookingRooms;
DELETE FROM Bookings;
USE wh_booking;
USE wh_booking;

CREATE TABLE IF NOT EXISTS Currencies (
    code VARCHAR(3) PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    symbol VARCHAR(5) NOT NULL,
    rate DECIMAL(10,4) NOT NULL
);

INSERT INTO Currencies (code, name, symbol, rate) VALUES
('GBP', 'British Pound', '£', 1.0000),
('USD', 'US Dollar', '$', 1.2700),
('EUR', 'Euro', '€', 1.1700)
ON DUPLICATE KEY UPDATE rate = VALUES(rate);

CREATE TABLE IF NOT EXISTS Features (
    feature_id INT AUTO_INCREMENT PRIMARY KEY,
    feature_name VARCHAR(50) NOT NULL UNIQUE,
    icon VARCHAR(10) NOT NULL
);

-- Many-to-many junction: a room type can have many features, a feature can belong to many types
CREATE TABLE IF NOT EXISTS RoomTypeFeatures (
    type_id INT,
    feature_id INT,
    PRIMARY KEY (type_id, feature_id),
    FOREIGN KEY (type_id) REFERENCES RoomTypes(type_id) ON DELETE CASCADE,
    FOREIGN KEY (feature_id) REFERENCES Features(feature_id) ON DELETE CASCADE
);

INSERT INTO Features (feature_name, icon) VALUES
('Free Wi-Fi', '📶'), ('Mini-bar', '🍸'), ('Flat-Screen TV', '📺'),
('Breakfast Option', '🍳'), ('Room Service', '🛎️')
ON DUPLICATE KEY UPDATE icon = VALUES(icon);

INSERT INTO RoomTypeFeatures (type_id, feature_id) VALUES
(1,1),(1,3),          -- Standard: Wifi, TV
(2,1),(2,2),(2,3),    -- Double: Wifi, Mini-bar, TV
(3,1),(3,3),(3,4),(3,5) -- Family: Wifi, TV, Breakfast, Room Service
ON DUPLICATE KEY UPDATE type_id = VALUES(type_id);