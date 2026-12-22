from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import pandas as pd
import logging
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import generate_password_hash, check_password_hash

from app.models.database import init_db, get_db
from app.services.fraud_detection_service import (
    detect_fraud_and_format,
    REQUIRED_COLUMNS,
)
from app.services.dataset_ingestion_service import (
    ingest_csv,
    get_datasets_for_user,
    get_transactions_by_dataset,
    dataset_belongs_to_user,
    sql_datasets_visible_in_reports,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger(__name__)

# Max multipart body size for uploads (e.g. /api/detect). Tune up if you need large demo CSVs.
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB

app = Flask(
    __name__,
    template_folder="app/fraud-dashboard/templates"
)
app.secret_key = "fraudguard-demo-secret-2024"
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

init_db()
logger.info("Application started and database initialized")


@app.errorhandler(RequestEntityTooLarge)
def handle_request_entity_too_large(_error):
    return jsonify({"error": "File is too large. Maximum size is 2 MB."}), 413


# ── Auth helpers ──────────────────────────────────────────────────────────────

def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, username, email FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            session.clear()
            return None
        return dict(row)
    finally:
        conn.close()


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if get_current_user() is None:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


# ── Whitelist helpers ─────────────────────────────────────────────────────────

def get_whitelist(user_id: int) -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT merchant FROM user_whitelist WHERE user_id = ? ORDER BY merchant",
            (user_id,)
        ).fetchall()
        return [r["merchant"] for r in rows]
    finally:
        conn.close()


def add_to_whitelist(user_id: int, merchant: str) -> None:
    conn = get_db()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO user_whitelist (user_id, merchant) VALUES (?, ?)",
            (user_id, merchant)
        )
        conn.commit()
    finally:
        conn.close()


def remove_from_whitelist(user_id: int, merchant: str) -> None:
    conn = get_db()
    try:
        conn.execute(
            "DELETE FROM user_whitelist WHERE user_id = ? AND LOWER(merchant) = LOWER(?)",
            (user_id, merchant)
        )
        conn.commit()
    finally:
        conn.close()


# ── Auth routes ───────────────────────────────────────────────────────────────

@app.route("/health", methods=["GET"])
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Backend is running."}), 200


@app.route("/login", methods=["GET", "POST"])
def login_page():
    if get_current_user():
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return render_template("login.html", error="All fields are required.", active_tab="login")

        conn = get_db()
        try:
            user = conn.execute(
                "SELECT id, username, password FROM users WHERE username = ?", (username,)
            ).fetchone()
        finally:
            conn.close()

        if user is None or not check_password_hash(user["password"], password):
            logger.warning(f"Login failed for user={username}")
            return render_template("login.html", error="Invalid username or password.", active_tab="login")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        logger.info(f"Login success: user={username}")
        return redirect(url_for("dashboard"))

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

        conn = get_db()
        try:
            existing = conn.execute(
                "SELECT id FROM users WHERE username = ? OR email = ?", (username, email)
            ).fetchone()
            if existing:
                return render_template("login.html", error="Username or email already exists.", active_tab="register")

            hashed = generate_password_hash(password)
            conn.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hashed)
            )
            conn.commit()
        finally:
            conn.close()

        logger.info(f"Register success: user={username}")
        return render_template("login.html", success="Account created successfully. Please sign in.", error=None, active_tab="login")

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

        conn = get_db()
        try:
            user = conn.execute(
                "SELECT id FROM users WHERE username = ? AND email = ?", (username, email)
            ).fetchone()
            if user is None:
                return render_template("forgot_password.html", error="No account found with that username and email.")

            hashed = generate_password_hash(new_password)
            conn.execute("UPDATE users SET password = ? WHERE id = ?", (hashed, user["id"]))
            conn.commit()
        finally:
            conn.close()

        logger.info(f"Password reset success: user={username}")
        return render_template("login.html", success="Password has been reset. You can now sign in.", error=None, active_tab="login")

    return render_template("forgot_password.html", error=None)


@app.route("/logout")
def logout_page():
    logger.info(f"User logout: user={session.get('username')}")
    session.clear()
    return redirect(url_for("login_page"))


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route("/")
@login_required
def dashboard():
    user = get_current_user()
    summary = {
        "total_transactions": 0,
        "flagged_transactions": 0,
        "high_risk_alerts": 0,
        "average_risk_score": "0.0%",
    }
    logger.info(f"Dashboard viewed by user={user['username']}")
    return render_template(
        "dashboard.html",
        user=user,
        summary=summary,
        required_columns=REQUIRED_COLUMNS,
    )


# ── Fraud detection API ───────────────────────────────────────────────────────

@app.route("/api/detect", methods=["POST"])
@login_required
def detect():
    logger.info("Detect API called")
    user = get_current_user()

    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400

    try:
        df = pd.read_csv(file)
        logger.info(f"File uploaded: filename={file.filename}, rows={len(df)}")

        ingest_csv(df, file.filename, uploaded_by=(user.get("username") or "").strip())

        result = detect_fraud_and_format(df, include_all=True)

        trusted_merchants = get_whitelist(user["id"])
        trusted_lower = [m.lower() for m in trusted_merchants]

        if trusted_lower:
            before = len(result["flagged_rows"])
            result["flagged_rows"] = [
                row for row in result["flagged_rows"]
                if not (row.get("is_flagged_combined") and str(row.get("merchant", "")).lower() in trusted_lower)
            ]
            result["total_flagged"] = sum(1 for r in result["flagged_rows"] if r.get("is_flagged_combined"))
            logger.info(f"Whitelist applied: before={before}, after={result['total_flagged']}")

        result["trusted_merchants"] = trusted_merchants

        logger.info(f"Detection complete: total={result['total_transactions']}, flagged={result['total_flagged']}")
        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Detection error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 400


# ── Whitelist API ─────────────────────────────────────────────────────────────

@app.route("/whitelist/<int:user_id>", methods=["GET"])
@login_required
def get_whitelist_api(user_id):
    current = get_current_user()
    if current["id"] != user_id:
        return jsonify({"error": "Forbidden"}), 403
    return jsonify({"status": "success", "trusted_merchants": get_whitelist(user_id)}), 200


@app.route("/whitelist/<int:user_id>", methods=["POST"])
@login_required
def add_whitelist_api(user_id):
    current = get_current_user()
    if current["id"] != user_id:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    merchant = (data.get("merchant") or "").strip()
    if not merchant:
        return jsonify({"error": "Merchant is required"}), 400

    add_to_whitelist(user_id, merchant)
    return jsonify({"status": "success", "message": "Merchant added.", "trusted_merchants": get_whitelist(user_id)}), 200


@app.route("/whitelist/<int:user_id>", methods=["DELETE"])
@login_required
def remove_whitelist_api(user_id):
    current = get_current_user()
    if current["id"] != user_id:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    merchant = (data.get("merchant") or "").strip()
    if not merchant:
        return jsonify({"error": "Merchant is required"}), 400

    remove_from_whitelist(user_id, merchant)
    return jsonify({"status": "success", "message": "Merchant removed.", "trusted_merchants": get_whitelist(user_id)}), 200


# ── History, Alerts, Reports ──────────────────────────────────────────────────

@app.route("/history")
@login_required
def history_page():
    user = get_current_user()
    datasets = get_datasets_for_user((user.get("username") or "").strip())
    return render_template("history.html", user=user, datasets=datasets)


@app.route("/api/history/<dataset_id>")
@login_required
def history_transactions(dataset_id):
    user = get_current_user()
    if not dataset_belongs_to_user(dataset_id, (user.get("username") or "").strip()):
        return jsonify({"error": "Not found"}), 404
    rows = get_transactions_by_dataset(dataset_id)
    return jsonify(rows), 200


@app.route("/alerts")
@login_required
def alerts_page():
    user = get_current_user()
    _vis = sql_datasets_visible_in_reports("d")
    conn = get_db()
    try:
        rows = conn.execute(
            f"""
            SELECT t.transaction_id, t.merchant, t.amount, t.timestamp,
                   t.z_score, t.reason, t.account_id, d.filename, d.created_at as upload_time
            FROM transactions t
            JOIN datasets d ON t.dataset_id = d.dataset_id
            WHERE t.is_flagged = 1 AND {_vis}
            ORDER BY t.z_score DESC, d.created_at DESC
            LIMIT 200
            """
        ).fetchall()
        alerts = [dict(r) for r in rows]
    finally:
        conn.close()
    return render_template("alerts.html", user=user, alerts=alerts)


@app.route("/reports")
@login_required
def reports_page():
    user = get_current_user()
    _vis = sql_datasets_visible_in_reports("d")
    conn = get_db()
    try:
        stats = conn.execute(
            f"""
            SELECT
                COUNT(DISTINCT d.dataset_id) as total_uploads,
                SUM(d.row_count) as total_transactions,
                SUM(t.is_flagged) as total_flagged,
                COUNT(DISTINCT CASE WHEN t.is_flagged=1 THEN t.merchant END) as flagged_merchants
            FROM datasets d
            LEFT JOIN transactions t ON d.dataset_id = t.dataset_id
            WHERE {_vis}
            """
        ).fetchone()

        top_merchants = conn.execute(
            f"""
            SELECT t.merchant, COUNT(*) as flagged_count, AVG(t.z_score) as avg_score
            FROM transactions t
            INNER JOIN datasets d ON t.dataset_id = d.dataset_id
            WHERE t.is_flagged = 1 AND t.merchant IS NOT NULL AND t.merchant != ''
              AND {_vis}
            GROUP BY t.merchant
            ORDER BY flagged_count DESC
            LIMIT 10
            """
        ).fetchall()

        recent_datasets = conn.execute(
            f"""
            SELECT d.filename, d.uploaded_by, d.row_count, d.created_at,
                   SUM(t.is_flagged) as flagged_count
            FROM datasets d
            LEFT JOIN transactions t ON d.dataset_id = t.dataset_id
            WHERE {_vis}
            GROUP BY d.dataset_id
            ORDER BY d.created_at DESC
            LIMIT 10
            """
        ).fetchall()

        stats = dict(stats) if stats else {}
        top_merchants = [dict(r) for r in top_merchants]
        recent_datasets = [dict(r) for r in recent_datasets]
    finally:
        conn.close()

    return render_template(
        "reports.html",
        user=user,
        stats=stats,
        top_merchants=top_merchants,
        recent_datasets=recent_datasets,
    )


if __name__ == "__main__":
    app.run(debug=True)
