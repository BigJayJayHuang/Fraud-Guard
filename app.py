from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import pandas as pd
import logging

from app.models.database import init_db
from app.services.fraud_detection_service import (
    detect_fraud_and_format,
    REQUIRED_COLUMNS,
)
from app.services.dataset_ingestion_service import ingest_csv
from app.controllers.whitelist_controller import whitelist_bp, user_repo

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(
    __name__,
    template_folder="app/fraud-dashboard/templates"
)
app.secret_key = "sprint4-demo-secret-key"
app.register_blueprint(whitelist_bp)

init_db()
logger.info("Application started and database initialized")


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
    logger.info("Health check requested")
    return jsonify({"status": "ok"}), 200


@app.route("/", methods=["GET"])
def dashboard():
    if "username" not in session:
        logger.warning("Dashboard access denied: no active session")
        return redirect(url_for("login_page"))

    logger.info(f"Dashboard viewed by user={session.get('username')}")
    return render_template(
        "dashboard.html",
        user=get_demo_user(),
        summary=get_summary(),
        required_columns=REQUIRED_COLUMNS
    )


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "GET":
        logger.info("Login page viewed")
        return render_template("login.html", active_tab="login")

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()

    if not username or not password:
        logger.warning("Login failed: missing username or password")
        return render_template(
            "login.html",
            error="Username and password are required.",
            active_tab="login"
        )

    session["username"] = username
    session["user_id"] = "u1"

    logger.info(f"Login success: user={username}")
    return redirect(url_for("dashboard"))


@app.route("/register", methods=["POST"])
def register_page():
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()

    if not username or not email or not password:
        logger.warning("Register failed: missing username, email, or password")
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
        logger.warning(f"Register failed for user={username}: {result['message']}")
        return render_template(
            "login.html",
            error=result["message"],
            active_tab="register"
        )

    logger.info(f"Register success: user={username}, email={email}")
    return render_template(
        "login.html",
        success="Account created successfully. Please sign in.",
        active_tab="login"
    )


@app.route("/logout", methods=["GET"])
def logout_page():
    logger.info(f"User logout: user={session.get('username')}")
    session.clear()
    return redirect(url_for("login_page"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password_page():
    if request.method == "GET":
        logger.info("Forgot password page viewed")
        return render_template("forgot_password.html")

    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    new_password = request.form.get("new_password", "").strip()

    if not username or not email or not new_password:
        logger.warning("Forgot password failed: incomplete form submission")
        return render_template(
            "forgot_password.html",
            error="Please complete all fields."
        )

    logger.info(f"Password reset submitted for user={username}, email={email}")
    return render_template(
        "login.html",
        success="Password reset submitted. Please sign in.",
        active_tab="login"
    )


@app.route("/alerts", methods=["GET"])
def alerts_page():
    if "username" not in session:
        logger.warning("Alerts page access denied: no active session")
        return redirect(url_for("login_page"))

    logger.info(f"Alerts page viewed by user={session.get('username')}")
    return render_template("alerts.html", user=get_demo_user())


@app.route("/reports", methods=["GET"])
def reports_page():
    if "username" not in session:
        logger.warning("Reports page access denied: no active session")
        return redirect(url_for("login_page"))

    logger.info(f"Reports page viewed by user={session.get('username')}")
    return render_template("reports.html", user=get_demo_user())


@app.route("/history", methods=["GET"])
def history_page():
    if "username" not in session:
        logger.warning("History page access denied: no active session")
        return redirect(url_for("login_page"))

    logger.info(f"History page viewed by user={session.get('username')}")
    return render_template("history.html", user=get_demo_user())


@app.route("/api/detect", methods=["POST"])
def detect():
    logger.info("Detect API called")

    if "file" not in request.files:
        logger.warning("Detect failed: no file uploaded")
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if file.filename == "":
        logger.warning("Detect failed: no file selected")
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".csv"):
        logger.warning(f"Detect failed: invalid file type filename={file.filename}")
        return jsonify({"error": "Only CSV files are supported"}), 400

    try:
        df = pd.read_csv(file)
        logger.info(f"File uploaded for detection: filename={file.filename}, rows={len(df)}")

        username = session.get("username", "unknown")
        ingest_csv(df, file.filename, uploaded_by=username)
        logger.info(f"Dataset ingested: filename={file.filename}, uploaded_by={username}")

        result = detect_fraud_and_format(df, include_all=True)
        logger.info(
            f"Detection completed: total_transactions={result.get('total_transactions', 0)}, "
            f"total_flagged={result.get('total_flagged', 0)}"
        )

        user_id = session.get("user_id", "u1")
        user = user_repo.get_by_id(user_id)

        trusted_merchants = []
        if user and getattr(user, "trusted_merchants", None):
            trusted_merchants = [m.lower() for m in user.trusted_merchants]

        if trusted_merchants:
            before_count = len(result["flagged_rows"])
            result["flagged_rows"] = [
                row for row in result["flagged_rows"]
                if str(row.get("merchant", "")).lower() not in trusted_merchants
            ]
            result["total_flagged"] = len(result["flagged_rows"])
            logger.info(
                f"Trusted merchant filtering applied: before={before_count}, "
                f"after={result['total_flagged']}, merchants={trusted_merchants}"
            )

        result["trusted_merchants"] = user.trusted_merchants if user else []

        logger.info("Detect API response returned successfully")
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Detection error: {str(e)}", exc_info=True)
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True)