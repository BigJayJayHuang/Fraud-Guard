from __future__ import annotations

import os
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from services.ingestion import parse_csv
from services.validation import allowed_file, validate_required_columns

upload_bp = Blueprint("upload", __name__)


@upload_bp.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(error):
    return jsonify({
        "status": "error",
        "message": "File is too large. Maximum size is 10 MB."
    }), 413


@upload_bp.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({
            "status": "error",
            "message": 'No file part in the request. Use form-data key "file".'
        }), 400

    uploaded_file = request.files["file"]

    if uploaded_file.filename == "":
        return jsonify({
            "status": "error",
            "message": "No file selected."
        }), 400

    if not allowed_file(uploaded_file.filename, current_app.config["ALLOWED_EXTENSIONS"]):
        return jsonify({
            "status": "error",
            "message": "Invalid file type. Please upload a CSV file."
        }), 400

    try:
        ingestion_result = parse_csv(uploaded_file)
    except ValueError as exc:
        return jsonify({
            "status": "error",
            "message": str(exc)
        }), 400

    missing_columns = validate_required_columns(
        ingestion_result.columns,
        current_app.config["REQUIRED_COLUMNS"],
    )
    if missing_columns:
        return jsonify({
            "status": "error",
            "message": "Missing required columns.",
            "missing_columns": missing_columns,
            "required_columns": current_app.config["REQUIRED_COLUMNS"],
        }), 400

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)

    safe_name = secure_filename(uploaded_file.filename)
    stored_name = f"{uuid4().hex}_{safe_name}"
    save_path = os.path.join(upload_folder, stored_name)

    uploaded_file.stream.seek(0)
    uploaded_file.save(save_path)

    return jsonify({
        "status": "success",
        "message": "File uploaded successfully.",
        "filename": safe_name,
        "stored_filename": stored_name,
        "rows": ingestion_result.rows,
        "columns": ingestion_result.columns,
        "preview": ingestion_result.preview,
    }), 200