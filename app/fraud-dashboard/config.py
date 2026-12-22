import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DATABASE_PATH = os.path.join(BASE_DIR, "fraudguard.db")
ALLOWED_EXTENSIONS = {"csv"}
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB (match root app.py)
REQUIRED_COLUMNS = [
    "transaction_id",
    "amount",
    "timestamp",
    "merchant",
]