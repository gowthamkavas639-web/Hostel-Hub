import os
from datetime import date
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

from database import get_connection, init_db

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-before-deployment")


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Admin WHERE username = %s", (username,))
        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin and check_password_hash(admin["password_hash"], password):
            session["admin_id"] = admin["admin_id"]
            session["admin_name"] = admin["username"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total FROM Students")
    students = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM Rooms")
    rooms = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM Rooms WHERE status = 'Available'")
    available = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM Rooms WHERE status = 'Occupied'")
    occupied = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM Complaints WHERE status = 'Pending'")
    pending = cursor.fetchone()["total"]
    cursor.close()
    conn.close()
    return render_template("dashboard.html", students=students, rooms=rooms,
                           available=available, occupied=occupied, pending=pending)


@app.route("/students", methods=["GET", "POST"])
@login_required
def students_page():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            try:
                cursor.execute("""
                    INSERT INTO Students (student_name, register_number, department, year, phone_number)
                    VALUES (%s, %s, %s, %s, %s)
                """, (request.form["student_name"].strip(),
                      request.form["register_number"].strip(),
                      request.form["department"].strip(),
                      request.form["year"],
                      request.form["phone_number"].strip()))
                conn.commit()
                flash("Student added successfully.", "success")
            except Exception:
                conn.rollback()
                flash("Could not add student. Check that the register number is unique.", "error")
        elif action == "delete":
            student_id = request.form.get("student_id")
            cursor.execute("SELECT room_id FROM Students WHERE student_id = %s", (student_id,))
            old = cursor.fetchone()
            cursor.execute("DELETE FROM Students WHERE student_id = %s", (student_id,))
            if old and old["room_id"]:
                cursor.execute("UPDATE Rooms SET status='Available' WHERE room_id=%s", (old["room_id"],))
            conn.commit()
            flash("Student deleted.", "success")
        cursor.close()
        conn.close()
        return redirect(url_for("students_page"))

    search = request.args.get("search", "").strip()
    if search:
        cursor.execute("""
            SELECT s.*, r.room_number FROM Students s
            LEFT JOIN Rooms r ON s.room_id = r.room_id
            WHERE s.register_number LIKE %s OR s.student_name LIKE %s
            ORDER BY s.student_id DESC
        """, (f"%{search}%", f"%{search}%"))
    else:
        cursor.execute("""
            SELECT s.*, r.room_number FROM Students s
            LEFT JOIN Rooms r ON s.room_id = r.room_id
            ORDER BY s.student_id DESC
        """)
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("students.html", students=students, search=search)


@app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        cursor.execute("""
            UPDATE Students SET student_name=%s, register_number=%s, department=%s,
            year=%s, phone_number=%s WHERE student_id=%s
        """, (request.form["student_name"].strip(), request.form["register_number"].strip(),
              request.form["department"].strip(), request.form["year"],
              request.form["phone_number"].strip(), student_id))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Student details updated.", "success")
        return redirect(url_for("students_page"))
    cursor.execute("SELECT * FROM Students WHERE student_id=%s", (student_id,))
    student = cursor.fetchone()
    cursor.close()
    conn.close()
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("students_page"))
    return render_template("edit_student.html", student=student)


@app.route("/rooms", methods=["GET", "POST"])
@login_required
def rooms_page():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            try:
                cursor.execute("INSERT INTO Rooms (room_number, capacity) VALUES (%s, %s)",
                               (request.form["room_number"].strip(), request.form["capacity"]))
                conn.commit()
                flash("Room added.", "success")
            except Exception:
                conn.rollback()
                flash("Room number already exists or details are invalid.", "error")
        elif action == "allocate":
            student_id = request.form["student_id"]
            room_id = request.form["room_id"]
            cursor.execute("SELECT capacity, status FROM Rooms WHERE room_id=%s", (room_id,))
            room = cursor.fetchone()
            cursor.execute("SELECT COUNT(*) AS total FROM Students WHERE room_id=%s", (room_id,))
            count = cursor.fetchone()["total"]
            cursor.execute("SELECT room_id FROM Students WHERE student_id=%s", (student_id,))
            student = cursor.fetchone()
            if room and student and student["room_id"] is None and count < room["capacity"]:
                cursor.execute("UPDATE Students SET room_id=%s WHERE student_id=%s", (room_id, student_id))
                cursor.execute("UPDATE Rooms SET status='Occupied' WHERE room_id=%s", (room_id,))
                conn.commit()
                flash("Room allocated successfully.", "success")
            else:
                conn.rollback()
                flash("Allocation not possible. Check student and room availability.", "error")
        elif action == "vacate":
            student_id = request.form["student_id"]
            cursor.execute("SELECT room_id FROM Students WHERE student_id=%s", (student_id,))
            student = cursor.fetchone()
            if student and student["room_id"]:
                room_id = student["room_id"]
                cursor.execute("UPDATE Students SET room_id=NULL WHERE student_id=%s", (student_id,))
                cursor.execute("SELECT COUNT(*) AS total FROM Students WHERE room_id=%s", (room_id,))
                remaining = cursor.fetchone()["total"]
                if remaining == 0:
                    cursor.execute("UPDATE Rooms SET status='Available' WHERE room_id=%s", (room_id,))
                conn.commit()
                flash("Room vacated.", "success")
        cursor.close()
        conn.close()
        return redirect(url_for("rooms_page"))

    cursor.execute("""
        SELECT r.*, COUNT(s.student_id) AS occupants
        FROM Rooms r LEFT JOIN Students s ON r.room_id=s.room_id
        GROUP BY r.room_id ORDER BY r.room_number
    """)
    rooms = cursor.fetchall()
    cursor.execute("SELECT student_id, student_name, register_number FROM Students WHERE room_id IS NULL ORDER BY student_name")
    unassigned = cursor.fetchall()
    cursor.execute("SELECT student_id, student_name, register_number FROM Students WHERE room_id IS NOT NULL ORDER BY student_name")
    assigned = cursor.fetchall()
    cursor.execute("SELECT room_id, room_number, capacity FROM Rooms WHERE status='Available' OR room_id IN (SELECT room_id FROM Students GROUP BY room_id HAVING COUNT(*) < (SELECT capacity FROM Rooms WHERE Rooms.room_id=Students.room_id))")
    available_rooms = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("rooms.html", rooms=rooms, unassigned=unassigned,
                           assigned=assigned, available_rooms=available_rooms)


@app.route("/fees", methods=["GET", "POST"])
@login_required
def fees_page():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        cursor.execute("""
            INSERT INTO Fees (student_id, amount, payment_date, status)
            VALUES (%s, %s, %s, %s)
        """, (request.form["student_id"], request.form["amount"],
              request.form.get("payment_date") or date.today().isoformat(),
              request.form["status"]))
        conn.commit()
        flash("Fee record saved.", "success")
        cursor.close()
        conn.close()
        return redirect(url_for("fees_page"))
    cursor.execute("""
        SELECT f.*, s.student_name, s.register_number
        FROM Fees f JOIN Students s ON f.student_id=s.student_id
        ORDER BY f.fee_id DESC
    """)
    fees = cursor.fetchall()
    cursor.execute("SELECT student_id, student_name, register_number FROM Students ORDER BY student_name")
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("fees.html", fees=fees, students=students)


@app.route("/complaints", methods=["GET", "POST"])
@login_required
def complaints_page():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            cursor.execute("""
                INSERT INTO Complaints (student_id, complaint_text)
                VALUES (%s, %s)
            """, (request.form["student_id"], request.form["complaint_text"].strip()))
            conn.commit()
            flash("Complaint submitted.", "success")
        elif action == "status":
            cursor.execute("UPDATE Complaints SET status=%s WHERE complaint_id=%s",
                           (request.form["status"], request.form["complaint_id"]))
            conn.commit()
            flash("Complaint status updated.", "success")
        cursor.close()
        conn.close()
        return redirect(url_for("complaints_page"))

    cursor.execute("""
        SELECT c.*, s.student_name, s.register_number
        FROM Complaints c JOIN Students s ON c.student_id=s.student_id
        ORDER BY c.complaint_id DESC
    """)
    complaints = cursor.fetchall()
    cursor.execute("SELECT student_id, student_name, register_number FROM Students ORDER BY student_name")
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("complaints.html", complaints=complaints, students=students)


@app.route("/submit-complaint", methods=["GET", "POST"])
def submit_complaint():
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        register_number = request.form["register_number"].strip()
        cursor.execute("SELECT student_id FROM Students WHERE register_number=%s", (register_number,))
        student = cursor.fetchone()
        if student:
            cursor.execute("INSERT INTO Complaints (student_id, complaint_text) VALUES (%s, %s)",
                           (student["student_id"], request.form["complaint_text"].strip()))
            conn.commit()
            flash("Your complaint has been submitted.", "success")
        else:
            flash("Register number not found. Please contact the hostel office.", "error")
        cursor.close()
        conn.close()
        return redirect(url_for("submit_complaint"))
    cursor.close()
    conn.close()
    return render_template("submit_complaint.html")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG") == "1")
