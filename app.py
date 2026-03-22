from flask import Flask, render_template, request, redirect, url_for, flash
import csv
import io

app = Flask(__name__)
app.secret_key = "dev-secret-key"

latest_upload_result = None

@app.route("/dashboard")
def dashboard():
    summary = {
        "total_transactions": 120,
        "flagged_transactions": 8,
        "high_risk_alerts": 3,
        "average_risk_score": 0.72
    }

    flagged_transactions = [
        {
            "transaction_id": "TXN-1001",
            "amount": "$950.00",
            "risk_score": 0.91,
            "severity": "High"
        },
        {
            "transaction_id": "TXN-1002",
            "amount": "$420.50",
            "risk_score": 0.68,
            "severity": "Medium"
        },
        {
            "transaction_id": "TXN-1003",
            "amount": "$1500.75",
            "risk_score": 0.95,
            "severity": "High"
        }
    ]

    return render_template(
        "dashboard.html",
        summary=summary,
        flagged_transactions=flagged_transactions,
        upload_result=latest_upload_result
    )

@app.route("/upload", methods=["POST"])
def upload_file():
    global latest_upload_result

    if "file" not in request.files:
        flash("No file part found in the request.", "error")
        return redirect(url_for("dashboard"))

    file = request.files["file"]

    if file.filename == "":
        flash("No file selected.", "error")
        return redirect(url_for("dashboard"))

    if not file.filename.lower().endswith(".csv"):
        flash("Invalid file type. Please upload a CSV file.", "error")
        return redirect(url_for("dashboard"))

    try:
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        reader = csv.DictReader(stream)

        required_columns = ["transaction_id", "transaction_time", "amount"]
        if reader.fieldnames is None:
            flash("The uploaded file is empty or invalid.", "error")
            return redirect(url_for("dashboard"))

        missing_columns = [col for col in required_columns if col not in reader.fieldnames]
        if missing_columns:
            flash(f"Missing required columns: {', '.join(missing_columns)}", "error")
            return redirect(url_for("dashboard"))

        rows = list(reader)
        rows_processed = len(rows)

        flagged_count = 0
        for row in rows:
            try:
                amount = float(row["amount"])
                if amount > 500:
                    flagged_count += 1
            except (ValueError, TypeError):
                continue

        latest_upload_result = {
            "filename": file.filename,
            "status": "Success",
            "rows_processed": rows_processed,
            "flagged_count": flagged_count
        }

        flash("File uploaded and processed successfully.", "success")
        return redirect(url_for("dashboard"))

    except Exception:
        flash("An error occurred while processing the file.", "error")
        return redirect(url_for("dashboard"))

if __name__ == "__main__":
    app.run(debug=True)