import uuid

import pandas as pd

from app.models.database import get_db
from app.services.fraud_detection_service import detect_fraud, REQUIRED_COLUMNS


def ingest_csv(df: pd.DataFrame, filename: str, uploaded_by: str = None) -> dict:
    """
    Parse a transaction DataFrame, run fraud detection, and persist
    both the dataset metadata and every transaction row to SQLite.

    Returns a summary dict with the dataset_id and row counts.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    result_df = detect_fraud(df)

    dataset_id = str(uuid.uuid4())
    row_count = len(result_df)

    conn = get_db()
    try:
        conn.execute(
            """
            INSERT INTO datasets (dataset_id, filename, uploaded_by, row_count)
            VALUES (?, ?, ?, ?)
            """,
            (dataset_id, filename, uploaded_by, row_count),
        )

        rows_to_insert = []
        for _, row in result_df.iterrows():
            rows_to_insert.append((
                dataset_id,
                str(row.get("transaction_id", "")),
                str(row.get("timestamp", "")),
                str(row.get("account_id", "")),
                float(row.get("amount", 0)),
                str(row.get("transaction_type", "")),
                str(row.get("merchant", "")),
                int(bool(row.get("is_flagged", False))),
                float(row.get("z_score", 0.0)),
                str(row.get("reason", "")),
            ))

        conn.executemany(
            """
            INSERT INTO transactions
                (dataset_id, transaction_id, timestamp, account_id,
                 amount, transaction_type, merchant,
                 is_flagged, z_score, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows_to_insert,
        )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    flagged_count = int(result_df["is_flagged"].sum())

    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "total_transactions": row_count,
        "total_flagged": flagged_count,
    }


def get_all_datasets() -> list[dict]:
    """Return all ingested datasets, most recent first."""
    conn = get_db()
    rows = conn.execute(
        "SELECT dataset_id, filename, uploaded_by, row_count, created_at "
        "FROM datasets ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_datasets_for_user(uploaded_by: str) -> list[dict]:
    """Return datasets uploaded by this app user (username), most recent first."""
    conn = get_db()
    rows = conn.execute(
        "SELECT dataset_id, filename, uploaded_by, row_count, created_at "
        "FROM datasets WHERE uploaded_by = ? ORDER BY created_at DESC",
        (uploaded_by,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def dataset_belongs_to_user(dataset_id: str, uploaded_by: str) -> bool:
    """True if this dataset row exists and was uploaded by the given username."""
    conn = get_db()
    row = conn.execute(
        "SELECT 1 FROM datasets WHERE dataset_id = ? AND uploaded_by = ? LIMIT 1",
        (dataset_id, uploaded_by),
    ).fetchone()
    conn.close()
    return row is not None


def get_transactions_by_dataset(dataset_id: str) -> list[dict]:
    """Return all transactions for a given dataset."""
    conn = get_db()
    rows = conn.execute(
        "SELECT transaction_id, timestamp, account_id, amount, "
        "transaction_type, merchant, is_flagged, z_score, reason "
        "FROM transactions WHERE dataset_id = ? ORDER BY id",
        (dataset_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
