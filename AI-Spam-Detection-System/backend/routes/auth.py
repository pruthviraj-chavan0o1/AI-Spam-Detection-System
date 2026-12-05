
"""User registration, login, logout and session endpoints."""

import re

from flask import Blueprint, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash

from database import DatabaseError, execute, fetch_one

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "All fields are required"}), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Enter a valid email address"}), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters"
        }), 400

    try:
        existing = fetch_one(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if existing:
            return jsonify({"error": "Email already registered"}), 409

        password_hash = generate_password_hash(password)

        user_id, _ = execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            """,
            (name, email, password_hash)
        )

        session.clear()
        session["user_id"] = user_id
        session.permanent = True

        return jsonify({
            "success": True,
            "message": "Registration successful",
            "user": {
                "id": user_id,
                "name": name,
                "email": email
            }
        }), 201

    except DatabaseError:
        return jsonify({"error": "Registration failed"}), 500


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    try:
        user = fetch_one(
            """
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = %s
            """,
            (email,)
        )

        if (
            not user
            or not user["password_hash"]
            or not check_password_hash(
                user["password_hash"], password
            )
        ):
            return jsonify({"error": "Invalid email or password"}), 401

        session.clear()
        session["user_id"] = user["id"]
        session.permanent = True

        return jsonify({
            "success": True,
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"]
            }
        })

    except DatabaseError:
        return jsonify({"error": "Login failed"}), 500


@auth_bp.get("/me")
def current_user():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"authenticated": False}), 401

    try:
        user = fetch_one(
            "SELECT id, name, email FROM users WHERE id = %s",
            (user_id,)
        )

        if not user:
            session.clear()
            return jsonify({"authenticated": False}), 401

        return jsonify({
            "authenticated": True,
            "user": user
        })

    except DatabaseError:
        return jsonify({"error": "Could not verify session"}), 500


@auth_bp.post("/logout")
def logout():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully"
    })
