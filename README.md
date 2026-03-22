# Transaction Anomaly & Fraud Detection Dashboard

A web-based dashboard for detecting and visualizing suspicious financial transactions using explainable anomaly detection methods.

## Description

This project is designed to help users identify potentially fraudulent or abnormal transactions from uploaded CSV files.  
Rather than relying only on a black-box score, the system emphasizes **explainability**, so users can understand why a transaction was flagged.

The platform is intended to support transaction monitoring, fraud analysis, and audit-friendly review workflows.

## Features

- upload transaction datasets in CSV format
- ingest and validate uploaded data
- run baseline fraud/anomaly detection
- generate interpretable anomaly explanations
- support dashboard visualization for suspicious transactions and alerts
- modular backend structure using controllers, services, models, and repositories

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3, Flask |
| Database | SQLite |
| Data Processing | pandas, scikit-learn, scipy |
| Frontend | HTML, CSS, JavaScript |
| Testing | pytest |
| Version Control | Git / GitLab |

## Folder Organization

```bash
fintech-512-final-project-oscar/
├── app/                        # Main application package
│   ├── controllers/            # Route handlers (HTTP requests)
│   ├── services/               # Business logic layer
│   ├── models/                 # Domain classes
│   ├── repositories/           # Database access layer
│   ├── templates/              # HTML templates
│   └── static/                 # CSS and JavaScript files
├── tests/                      # Unit and integration tests
├── data/uploads/               # Uploaded CSV transaction files
├── docs/                       # Project documentation
├── migrations/                 # Database migration scripts
├── Sprints/                    # Sprint documents and reports
├── app.py                      # Application entry point
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
└── README.md