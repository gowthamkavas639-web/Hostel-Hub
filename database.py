import os
import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

# Load .env from the project folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(BASE_DIR, ".env")
load_dotenv(ENV_FILE, override=True)


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "hostel_hub")
    )


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Admin (
            admin_id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Rooms (
            room_id INT AUTO_INCREMENT PRIMARY KEY,
            room_number VARCHAR(20) NOT NULL UNIQUE,
            capacity INT NOT NULL,
            status ENUM('Available','Occupied') DEFAULT 'Available'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            student_name VARCHAR(100) NOT NULL,
            register_number VARCHAR(30) NOT NULL UNIQUE,
            department VARCHAR(80) NOT NULL,
            year INT NOT NULL,
            phone_number VARCHAR(20) NOT NULL,
            room_id INT NULL,
            FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
            ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Fees (
            fee_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            amount DECIMAL(10,2) NOT NULL,
            payment_date DATE NOT NULL,
            status ENUM('Paid','Pending') NOT NULL DEFAULT 'Pending',
            FOREIGN KEY (student_id) REFERENCES Students(student_id)
            ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Complaints (
            complaint_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            complaint_text TEXT NOT NULL,
            status ENUM('Pending','Resolved') NOT NULL DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES Students(student_id)
            ON DELETE CASCADE
        )
    """)

    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD")

    if password:
        cursor.execute(
            "SELECT admin_id FROM Admin WHERE username=%s",
            (username,)
        )

        if cursor.fetchone() is None:
            cursor.execute(
                "INSERT INTO Admin (username, password_hash) VALUES (%s, %s)",
                (username, generate_password_hash(password))
            )

    conn.commit()
    cursor.close()
    conn.close()