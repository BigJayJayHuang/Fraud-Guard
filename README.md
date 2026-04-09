# Fraud Detection Dashboard — Team Oscar

A web-based financial fraud detection application built with Flask. Upload a CSV of transactions and the system flags anomalies using both rule-based statistical methods and an Isolation Forest machine learning model.

---

## Features

- **User Authentication** — Register, login, and logout with secure password hashing. Rate-limited to prevent brute-force attacks.
- **CSV Upload & Validation** — Upload transaction data in CSV format. The system validates headers and file type before processing.
- **Rule-Based Detection** — Flags transactions with abnormal z-scores relative to historical patterns.
- **Isolation Forest ML Scoring** — A trained machine learning model scores each transaction for anomalous behavior (`ml_score`). Results are combined with rule-based flags into a single `is_flagged_combined` field.
- **Explainability** — Click any flagged transaction to see which features contributed to the flag.
- **Merchant Whitelist** — Mark trusted merchants as safe. Whitelisted merchants are excluded from future flagged results.
- **Recurring Transaction Recognition** — Transactions matching a known pattern (same account, amount ±5%, same merchant, weekly/monthly cadence) are labeled "Recurring" and excluded from anomaly flags.

---

## Requirements

- Python 3.10+
- pip

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://gitlab.oit.duke.edu/team-oscar/fintech-512-final-project-oscar.git
cd fintech-512-final-project-oscar
```

### 2. Navigate to the app directory

```bash
cd app/fraud-dashboard
```

### 3. Create and activate a virtual environment (recommended)

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

Dependencies include:
- Flask 3.0.3
- flask-cors 4.0.1
- pandas 2.2.2
- numpy 1.26.4
- scikit-learn 1.5.1
- scipy 1.13.1
- python-dotenv 1.0.1
- pytest 8.3.2

### 5. Run the app

```bash
python3 app.py
```

The app will be available at `http://localhost:5000`.

---

## Usage Example

1. Open `http://localhost:5000` in your browser.
2. Register a new account or log in with existing credentials.
3. Click **Upload** and select a CSV file containing transaction data.
4. The results table displays every transaction with:
   - `is_flagged` — rule-based flag
   - `ml_score` — Isolation Forest anomaly score
   - `is_flagged_combined` — flagged by either method
   - `Recurring` badge — known recurring transactions (not flagged)
5. Click any row to see an explainability breakdown.
6. Click **Add to Whitelist** on a trusted merchant to suppress future flags.
7. Re-upload the same CSV — whitelisted merchants will no longer appear as flagged.

### Sample CSV format

Your CSV should include the following columns:

| Column | Description |
|--------|-------------|
| `account_id` | Unique account identifier |
| `amount` | Transaction amount |
| `merchant` | Merchant name |
| `timestamp` | Transaction datetime |
| `transaction_type` | Type of transaction (e.g. purchase, transfer) |

A sample file is provided at `data/sample/creditcard_sample.csv`.

---

## Running Tests

From the **project root directory** (not `app/fraud-dashboard`):

```bash
python3 -m pytest tests/ -v
```

This runs all unit tests including:
- `test_auth_service.py` — AuthService register, login, logout
- `test_fraud_detection_service.py` — fraud detection logic
- `test_dataset_ingestion.py` — CSV ingestion and validation

---

## Project Structure

```
fintech-512-final-project-oscar/
├── app/
│   └── fraud-dashboard/
│       ├── app.py                  # Flask app entry point
│       ├── config.py               # App configuration
│       ├── requirements.txt        # Python dependencies
│       ├── models/                 # Database models
│       ├── routes/                 # Flask route blueprints
│       ├── services/               # Business logic
│       │   ├── auth.py             # Authentication service
│       │   ├── fraud_detection_service.py
│       │   └── ...
│       └── templates/             # HTML templates
├── data/
│   └── sample/
│       └── creditcard_sample.csv  # Sample transaction data
├── tests/                         # Unit tests
├── conftest.py                    # Pytest path configuration
└── Sprints/                       # Sprint documentation
```

---

## Team Oscar

| Name | Role |
|------|------|
| Yifan | Data & Models |
| Tiancheng | Detection Engine & ML |
| Siyuan | Frontend |
| Jason | Backend & Security |
| Dahlia | Coordination & Documentation |
