from __future__ import annotations

import os
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import RequestEntityTooLarge

import config
from models.database import init_db
from routes.upload import upload_bp
from services.auth import get_current_user, login, logout, register, reset_password


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if get_current_user() is None:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


def create_app() -> Flask:
    app = Flask(__name__, template_folder="templates")
    app.config["UPLOAD_FOLDER"] = config.UPLOAD_FOLDER
    app.config["ALLOWED_EXTENSIONS"] = config.ALLOWED_EXTENSIONS
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH
    app.config["REQUIRED_COLUMNS"] = config.REQUIRED_COLUMNS
    app.config["SECRET_KEY"] = "dev-secret-key"

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    init_db()
    app.register_blueprint(upload_bp, url_prefix="/api")

    # ── Auth routes ──────────────────────────────────────────────

    @app.route("/login", methods=["GET", "POST"])
    def login_page():
        if get_current_user():
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            if not username or not password:
                return render_template("login.html", error="All fields are required.", active_tab="login")

            result = login(username, password)
            if result["success"]:
                return redirect(url_for("dashboard"))
            return render_template("login.html", error=result["message"], active_tab="login")

        return render_template("login.html", error=None, success=None, active_tab="login")

    @app.route("/register", methods=["GET", "POST"])
    def register_page():
        if get_current_user():
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            password = request.form.get("password", "")

            if not username or not email or not password:
                return render_template("login.html", error="All fields are required.", active_tab="register")

            if len(password) < 6:
                return render_template("login.html", error="Password must be at least 6 characters.", active_tab="register")

            result = register(username, password, email)
            if result["success"]:
                return render_template("login.html", success=result["message"], active_tab="login")
            return render_template("login.html", error=result["message"], active_tab="register")

        return render_template("login.html", error=None, success=None, active_tab="register")

    @app.route("/forgot-password", methods=["GET", "POST"])
    def forgot_password_page():
        if get_current_user():
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            new_password = request.form.get("new_password", "")

            if not username or not email or not new_password:
                return render_template("forgot_password.html", error="All fields are required.")

            if len(new_password) < 6:
                return render_template("forgot_password.html", error="Password must be at least 6 characters.")

            result = reset_password(username, email, new_password)
            if result["success"]:
                return render_template("login.html", success=result["message"], error=None, active_tab="login")
            return render_template("forgot_password.html", error=result["message"])

        return render_template("forgot_password.html", error=None)

    @app.route("/logout")
    def logout_page():
        logout()
        return redirect(url_for("login_page"))

    # ── Dashboard (protected) ───────────────────────────────────

    @app.get("/")
    @login_required
    def dashboard():
        user = get_current_user()
        summary = {
            "total_transactions": 0,
            "flagged_transactions": 0,
            "high_risk_alerts": 0,
            "average_risk_score": 0,
        }

        return render_template(
            "dashboard.html",
            summary=summary,
            upload_result=None,
            flagged_transactions=[],
            user=user,
            required_columns=app.config["REQUIRED_COLUMNS"],
        )

    @app.get("/api/health")
    def health_check():
        return jsonify({"status": "ok", "message": "Backend is running."}), 200

    @app.errorhandler(RequestEntityTooLarge)
    def handle_large_file(error):
        return jsonify({
            "status": "error",
            "message": "File is too large. Maximum size is 10 MB."
        }), 413

    @app.get("/alerts")
    @login_required
    def alerts():
        user = get_current_user()
        return render_template("alerts.html", user=user)

    @app.get("/reports")
    @login_required
    def reports():
        user = get_current_user()
        return render_template("reports.html", user=user)

    @app.get("/history")
    @login_required
    def history():
        user = get_current_user()
        return render_template("history.html", user=user)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)
