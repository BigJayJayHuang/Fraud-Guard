from flask import Flask, render_template

app = Flask(__name__)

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
        flagged_transactions=flagged_transactions
    )

if __name__ == "__main__":
    app.run(debug=True)