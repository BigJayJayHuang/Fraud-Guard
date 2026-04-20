import os
import sqlite3

DATABASE_PATH = os.path.join(
    os.path.abspath(os.path.dirname(__file__)), "..", "..", "fraudguard.db"
)


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    NOT NULL UNIQUE,
            email       TEXT    NOT NULL UNIQUE,
            password    TEXT    NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_whitelist (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            merchant    TEXT    NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, merchant)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS datasets (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id      TEXT    NOT NULL UNIQUE,
            filename        TEXT    NOT NULL,
            uploaded_by     TEXT,
            row_count       INTEGER NOT NULL DEFAULT 0,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            dataset_id          TEXT    NOT NULL,
            transaction_id      TEXT    NOT NULL,
            timestamp           TEXT,
            account_id          TEXT,
            amount              REAL,
            transaction_type    TEXT,
            merchant            TEXT,
            is_flagged          INTEGER NOT NULL DEFAULT 0,
            z_score             REAL    NOT NULL DEFAULT 0.0,
            reason              TEXT,
            created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id)
        )
    """)

    conn.commit()
    conn.close()
