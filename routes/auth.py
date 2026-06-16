from flask import Blueprint, request, jsonify, session, render_template
from database.db import get_db
from utils.auth import hash_password, verify_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")


@auth_bp.route("/register", methods=["GET"])
def register_page():
    return render_template("register.html")


@auth_bp.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    course = data.get("course", "Data Science")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT id FROM students WHERE email=?", (email,))
    if c.fetchone():
        conn.close()
        return jsonify({"error": "Email already registered"}), 409

    password_hash = hash_password(password)
    c.execute("""
        INSERT INTO students (name, email, password_hash, enrolled_course)
        VALUES (?,?,?,?)
    """, (name, email, password_hash, course))
    conn.commit()
    student_id = c.lastrowid
    conn.close()

    session["student_id"] = student_id
    session["student_name"] = name
    session["student_email"] = email

    return jsonify({"message": "Registration successful", "student_id": student_id, "name": name}), 201


@auth_bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, name, email, password_hash FROM students WHERE email=?", (email,))
    student = c.fetchone()

    if not student or not verify_password(password, student["password_hash"]):
        conn.close()
        return jsonify({"error": "Invalid email or password"}), 401

    # Update last active
    c.execute("UPDATE students SET last_active=datetime('now') WHERE id=?", (student["id"],))
    conn.commit()
    conn.close()

    session["student_id"] = student["id"]
    session["student_name"] = student["name"]
    session["student_email"] = student["email"]

    return jsonify({"message": "Login successful", "student_id": student["id"], "name": student["name"]}), 200


@auth_bp.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.route("/api/me", methods=["GET"])
def me():
    if "student_id" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    return jsonify({
        "student_id": session["student_id"],
        "name": session["student_name"],
        "email": session["student_email"]
    }), 200
