CREATE DATABASE IF NOT EXISTS hostel_hub;
USE hostel_hub;

CREATE TABLE IF NOT EXISTS Admin (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS Rooms (
    room_id INT AUTO_INCREMENT PRIMARY KEY,
    room_number VARCHAR(20) NOT NULL UNIQUE,
    capacity INT NOT NULL,
    status ENUM('Available','Occupied') DEFAULT 'Available'
);

CREATE TABLE IF NOT EXISTS Students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    register_number VARCHAR(30) NOT NULL UNIQUE,
    department VARCHAR(80) NOT NULL,
    year INT NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    room_id INT NULL,
    FOREIGN KEY (room_id) REFERENCES Rooms(room_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS Fees (
    fee_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_date DATE NOT NULL,
    status ENUM('Paid','Pending') NOT NULL DEFAULT 'Pending',
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Complaints (
    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    complaint_text TEXT NOT NULL,
    status ENUM('Pending','Resolved') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE
);

-- Optional sample data. Run after tables are created.
INSERT IGNORE INTO Rooms (room_number, capacity, status) VALUES
('A101', 2, 'Available'), ('A102', 2, 'Available'),
('B201', 3, 'Available'), ('B202', 3, 'Available');

INSERT IGNORE INTO Students
(student_name, register_number, department, year, phone_number)
VALUES
('Arun Kumar', 'IT2026001', 'Information Technology', 2, '9876543210'),
('Priya S', 'IT2026002', 'Information Technology', 2, '9876543211'),
('Kavin R', 'CSE2026001', 'Computer Science', 2, '9876543212');
