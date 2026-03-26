from __future__ import annotations

import sqlite3

from flask import session
from werkzeug.security import check_password_hash, generate_password_hash

from models.database import get_db


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def check_password(password: str, hashed: str) -> bool:
    return check_password_hash(hashed, password)


def register(username: str, password: str, email: str) -> dict:
    """Create a new user. Returns dict with 'success' bool and 'message'."""
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if existing:
            return {"success": False, "message": "Username already exists."}

        existing_email = conn.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()
        if existing_email:
            return {"success": False, "message": "Email already registered."}

        hashed = hash_password(password)
        conn.execute(
            "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
            (username, email, hashed),
        )
        conn.commit()
        return {"success": True, "message": "Account created successfully."}
    except sqlite3.IntegrityError:
        return {"success": False, "message": "Username or email already exists."}
    finally:
        conn.close()


def login(username: str, password: str) -> dict:
    """Authenticate user and create session. Returns dict with 'success' bool and 'message'."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user is None:
            return {"success": False, "message": "Invalid username or password."}

        if not check_password(password, user["password"]):
            return {"success": False, "message": "Invalid username or password."}

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return {"success": True, "message": "Login successful."}
    finally:
        conn.close()


def logout() -> None:
    session.clear()


def reset_password(username: str, email: str, new_password: str) -> dict:
    """Reset a user's password after verifying username + email match."""
    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id FROM users WHERE username = ? AND email = ?",
            (username, email),
        ).fetchone()

        if user is None:
            return {"success": False, "message": "No account found with that username and email."}

        hashed = hash_password(new_password)
        conn.execute(
            "UPDATE users SET password = ? WHERE id = ?",
            (hashed, user["id"]),
        )
        conn.commit()
        return {"success": True, "message": "Password has been reset. You can now sign in."}
    finally:
        conn.close()


def get_current_user() -> dict | None:
    """Return the current logged-in user from session, or None."""
    user_id = session.get("user_id")
    if user_id is None:
        return None

    conn = get_db()
    try:
        user = conn.execute(
            "SELECT id, username, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            session.clear()
            return None
        return dict(user)
    finally:
        conn.close()
