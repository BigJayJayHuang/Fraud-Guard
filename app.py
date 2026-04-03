from flask import Flask, request, jsonify
import pandas as pd

from app.services.fraud_detection_service import detect_fraud
from app.controllers.whitelist_controller import whitelist_bp

app = Flask(__name__)
app.register_blueprint(whitelist_bp)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/api/detect", methods=["POST"])
def detect():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]

    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400

    try:
        df = pd.read_csv(file)
        result_df = detect_fraud(df)

        flagged_rows = result_df[result_df["is_flagged"]][
            [
                "transaction_id",
                "timestamp",
                "account_id",
                "amount",
                "transaction_type",
                "merchant",
                "is_flagged",
                "z_score",
                "reason",
            ]
        ].to_dict(orient="records")

        return jsonify(
            {
                "flagged_rows": flagged_rows,
                "total_transactions": len(result_df),
                "total_flagged": int(result_df["is_flagged"].sum()),
            }
        ), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True)
