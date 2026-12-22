import os
import uuid

import pandas as pd

from app.models.database import get_db
from app.services.fraud_detection_service import detect_fraud, REQUIRED_COLUMNS

# Synthetic bulk demo: one row per account/merchant; kept out of history and aggregates.
_HIDDEN_DATASET_BASENAMES_LOWER = frozenset({"live_demo3.csv"})


def dataset_filename_hidden_from_views(filename: str | None) -> bool:
    """True for datasets that should not appear in history, reports, or alerts."""
    base = os.path.basename((filename or "").strip()).lower()
    return base in _HIDDEN_DATASET_BASENAMES_LOWER


def sql_datasets_visible_in_reports(alias: str = "d") -> str:
    """SQL fragment: dataset is included in reports/alerts aggregates (use in WHERE)."""
    listed = ", ".join(f"'{b}'" for b in sorted(_HIDDEN_DATASET_BASENAMES_LOWER))
    return f"LOWER(TRIM(COALESCE({alias}.filename, ''))) NOT IN ({listed})"


def _delete_datasets_same_file_for_user(filename_basename: str, uploaded_by: str) -> None:
    """
    Remove prior dataset(s) for this uploader when the file basename matches,
    so re-uploading the same filename replaces the previous history entry.
    """
    uploaded_by_key = (uploaded_by or "").strip()
    filename_key = (filename_basename or "").strip()
    if not filename_key or not uploaded_by_key:
        return
    conn = get_db()
    try:
        # TRIM so rows stored with accidental spaces still match the logged-in user
        cur = conn.execute(
            """
            SELECT dataset_id, filename FROM datasets
            WHERE TRIM(COALESCE(uploaded_by, '')) = ?
            """,
            (uploaded_by_key,),
        )
        to_delete = [
            row["dataset_id"]
            for row in cur.fetchall()
            if os.path.basename((row["filename"] or "").strip()) == filename_key
        ]
        for did in to_delete:
            conn.execute("DELETE FROM transactions WHERE dataset_id = ?", (did,))
            conn.execute("DELETE FROM datasets WHERE dataset_id = ?", (did,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def ingest_csv(df: pd.DataFrame, filename: str, uploaded_by: str = None) -> dict:
    """
    Parse a transaction DataFrame, run fraud detection, and persist
    both the dataset metadata and every transaction row to SQLite.

    Re-uploading with the same file name (per uploader) removes the old dataset
    so Transaction History keeps only the latest of each name.

    Returns a summary dict with the dataset_id and row counts.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    uploaded_by_key = (uploaded_by or "").strip()
    filename_basename = (os.path.basename(filename or "") or "upload.csv").strip() or "upload.csv"
    _delete_datasets_same_file_for_user(filename_basename, uploaded_by_key)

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
            (dataset_id, filename_basename, uploaded_by_key, row_count),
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
        "filename": filename_basename,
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
    return [dict(r) for r in rows if not dataset_filename_hidden_from_views(r["filename"])]


def get_datasets_for_user(uploaded_by: str) -> list[dict]:
    """Return datasets uploaded by this app user (username), most recent first."""
    key = (uploaded_by or "").strip()
    conn = get_db()
    rows = conn.execute(
        "SELECT dataset_id, filename, uploaded_by, row_count, created_at "
        "FROM datasets WHERE TRIM(COALESCE(uploaded_by, '')) = ? ORDER BY created_at DESC",
        (key,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows if not dataset_filename_hidden_from_views(r["filename"])]


def dataset_belongs_to_user(dataset_id: str, uploaded_by: str) -> bool:
    """True if this dataset row exists and was uploaded by the given username."""
    key = (uploaded_by or "").strip()
    conn = get_db()
    row = conn.execute(
        """
        SELECT filename FROM datasets
        WHERE dataset_id = ? AND TRIM(COALESCE(uploaded_by, '')) = ?
        LIMIT 1
        """,
        (dataset_id, key),
    ).fetchone()
    conn.close()
    if row is None:
        return False
    return not dataset_filename_hidden_from_views(row["filename"])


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
