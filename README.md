# Fraud Guard

A Flask web app that flags suspicious financial transactions. Upload a CSV and it checks every row two ways: simple rules you can read, and an Isolation Forest machine learning model.

Built by Team Oscar for Duke FINTECH 512 (Spring 2026).

## What it does

- **Accounts:** register, log in and reset a password. Passwords are stored hashed.
- **CSV upload:** checks the required columns, then saves the data to SQLite. Uploading the same file name again replaces the earlier version.
- **Two kinds of detection:** a transaction is flagged if either the rules or the model flags it.
- **Reasons:** rule-based flags come with a plain-English explanation.
- **Trusted merchants:** whitelist a merchant to hide its flagged transactions from your detection results.
- **History, alerts and reports:** look back at past uploads, flagged transactions and the most-flagged merchants.

### The rules

| Rule | Flags when |
|------|------------|
| High amount | Amount is more than 3 standard deviations above the file's average |
| Unusual hour | Transaction happens between 00:00 and 05:59 |
| High frequency | More than 3 transactions from one account in the same clock hour |

Repeat payments (same account and merchant, amount within 5%, weekly or monthly) are marked as recurring and not flagged.

The model uses three inputs: amount, hour and transaction type.

## Run it

You need Python 3.12. Run everything from the main project folder.

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://localhost:5000, register an account and upload `sample_valid_transactions.csv`. The database (`fraudguard.db`) is created the first time you run the app.

On a Mac, if port 5000 is already taken by AirPlay Receiver, use `flask --app app.py run --port 5001`.

## CSV format

| Column | Example |
|--------|---------|
| `transaction_id` | `T001` |
| `timestamp` | `2026-04-01 14:30:00` |
| `account_id` | `A100` |
| `amount` | `42.50` |
| `transaction_type` | `payment`, `transfer`, `withdrawal`, `deposit`, `purchase` or `refund` |
| `merchant` | `Whole Foods` |

Files can be up to 2 MB. There are more examples in `data/`. `data/Live_demo3.csv` is about 13 MB, so it gets rejected unless you raise `MAX_UPLOAD_BYTES` in `app.py`. `data/sample/creditcard_sample.csv` is Kaggle training data and can't be uploaded to the app.

## Tests

```bash
python -m pytest tests/ -v
```

**The tests overwrite the real model** (`app/models/isolation_forest.pkl`) with a small dummy one, and uploads fail until you put it back:

```bash
git checkout -- app/models/isolation_forest.pkl
```

To train a new model from `data/features.csv` instead, run `python app/services/train_isolation_forest.py`.

## Project layout

```
app.py                      Main app: start here
app/
  services/                 Fraud detection, CSV import, model training
  models/                   Database setup and the trained model
  fraud-dashboard/
    templates/              The web pages the main app uses
    app.py                  Earlier, simpler version of the app
data/                       Demo CSVs and training features
tests/                      Unit tests
Sprints/                    Sprint reports and the final presentation
threat-model/               Threat model
log_design.md               Security logging design
```

## Known limits

This is a class project, not something to run in production.

- The Flask secret key is written in the code and debug mode is on.
- Password reset only asks for a username and email.
- Alerts and reports show data from all users, not just your own.
- The saved model was trained with scikit-learn 1.8.0, while `requirements.txt` pins 1.5.1. It loads and runs, but with a version warning.
- The model learned from a 500-row sample where transaction type was always 0, so that input adds little.

## Team

| Name | Role |
|------|------|
| Yifan | Data and models |
| Tiancheng | Detection engine and ML |
| Siyuan | Frontend |
| Jason | Backend and security |
| Dahlia | Coordination and documentation |

Training data: [Credit Card Fraud Detection](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) on Kaggle.
