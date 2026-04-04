from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import pandas as pd

from app.services.fraud_detection_service import detect_fraud, REQUIRED_COLUMNS
from app.controllers.whitelist_controller import whitelist_bp, user_repo

app = Flask(
    __name__,
    template_folder="app/fraud-dashboard/templates"
)
app.secret_key = "sprint4-demo-secret-key"
app.register_blueprint(whitelist_bp)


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

    session["username"] = username
    session["user_id"] = "u1"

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
        result_df = detect_fraud(df)

        user_id = session.get("user_id", "u1")
        user = user_repo.get_by_id(user_id)

        trusted_merchants = []
        if user:
            trusted_merchants = [merchant.lower() for merchant in user.trusted_merchants]

        flagged_df = result_df[result_df["is_flagged"]].copy()

        if trusted_merchants:
            flagged_df = flagged_df[
                ~flagged_df["merchant"].fillna("").astype(str).str.lower().isin(trusted_merchants)
            ].copy()

        flagged_rows = flagged_df[
            [
                "transaction_id",
                "timestamp",
                "account_id",
                "amount",
                "transaction_type",
                "merchant",
                "is_flagged",
                "z_score",
                "reason",
            ]
        ].to_dict(orient="records")

        high_risk_alerts = int((flagged_df["z_score"] >= 2.5).sum()) if not flagged_df.empty else 0
        avg_score = round(float(flagged_df["z_score"].mean()), 2) if not flagged_df.empty else 0.0

        return jsonify(
            {
                "flagged_rows": flagged_rows,
                "total_transactions": int(len(result_df)),
                "total_flagged": int(len(flagged_df)),
                "high_risk_alerts": high_risk_alerts,
                "average_risk_score": avg_score,
                "trusted_merchants": user.trusted_merchants if user else []
            }
        ), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True)