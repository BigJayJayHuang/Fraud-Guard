from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import pandas as pd

from app.models.database import init_db
from app.services.fraud_detection_service import (
    detect_fraud_and_format,
    REQUIRED_COLUMNS,
)
from app.services.dataset_ingestion_service import ingest_csv
from app.controllers.whitelist_controller import whitelist_bp, user_repo

app = Flask(
    __name__,
    template_folder="app/fraud-dashboard/templates"
)
app.secret_key = "sprint4-demo-secret-key"
app.register_blueprint(whitelist_bp)

init_db()


def get_demo_user():
    username = session.get("username", "siyuan")
    return {
        "id": "u1",
        "username": username
    }


def get_summary():
    return {
        "total_transactions": 0,
        "flagged_transactions": 0,
        "high_risk_alerts": 0,
        "average_risk_score": "0.00"
    }


@app.route("/health", methods=["GET"])
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/", methods=["GET"])
def dashboard():
    if "username" not in session:
        return redirect(url_for("login_page"))

    return render_template(
        "dashboard.html",
        user=get_demo_user(),
        summary=get_summary(),
        required_columns=REQUIRED_COLUMNS
    )


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "GET":
        return render_template("login.html", active_tab="login")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    if not username or not password:
        return render_template(
            "login.html",
            error="Username and password are required.",
            active_tab="login"
        )

    session["username"] = username
    session["user_id"] = "u1"

    return redirect(url_for("dashboard"))


@app.route("/register", methods=["POST"])
def register_page():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()

    if not username or not email or not password:
        return render_template(
            "login.html",
            error="Please fill in username, email, and password.",
            active_tab="register"
        )

    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "app", "fraud-dashboard"))
    from services.auth import register as auth_register

    result = auth_register(username, password, email)

    if not result["success"]:
        return render_template(
            "login.html",
            error=result["message"],
            active_tab="register"
        )

    return render_template(
        "login.html",
        success="Account created successfully. Please sign in.",
        active_tab="login"
    )


@app.route("/logout", methods=["GET"])
def logout_page():
    session.clear()
    return redirect(url_for("login_page"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password_page():
    if request.method == "GET":
        return render_template("forgot_password.html")

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    new_password = request.form.get("new_password", "").strip()

    if not username or not email or not new_password:
        return render_template(
            "forgot_password.html",
            error="Please complete all fields."
        )

    return render_template(
        "login.html",
        success="Password reset submitted. Please sign in.",
        active_tab="login"
    )


@app.route("/alerts", methods=["GET"])
def alerts_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    return render_template("alerts.html", user=get_demo_user())


@app.route("/reports", methods=["GET"])
def reports_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    return render_template("reports.html", user=get_demo_user())


@app.route("/history", methods=["GET"])
def history_page():
    if "username" not in session:
        return redirect(url_for("login_page"))

    return render_template("history.html", user=get_demo_user())


@app.route("/api/detect", methods=["POST"])
def detect():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400

    try:
        df = pd.read_csv(file)

        username = session.get("username", "unknown")
        ingest_csv(df, file.filename, uploaded_by=username)

        result = detect_fraud_and_format(df, include_all = True)

        user_id = session.get("user_id", "u1")
        user = user_repo.get_by_id(user_id)

        trusted_merchants = []
        if user and getattr(user, "trusted_merchants", None):
            trusted_merchants = [m.lower() for m in user.trusted_merchants]

        if trusted_merchants:
            result["flagged_rows"] = [
                row for row in result["flagged_rows"]
                if str(row.get("merchant", "")).lower() not in trusted_merchants
            ]
            result["total_flagged"] = len(result["flagged_rows"])

        result["trusted_merchants"] = user.trusted_merchants if user else []

        return jsonify(result), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True)