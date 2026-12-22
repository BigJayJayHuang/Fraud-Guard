from __future__ import annotations

import io
import unittest

from app import create_app


class UploadRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)

    def test_valid_csv_upload(self):
        csv_data = (
            "transaction_id,amount,timestamp,merchant\n"
            "tx_1,10.50,2025-03-01T10:30:00,Amazon\n"
        )
        response = self.client.post(
            "/api/upload",
            data={"file": (io.BytesIO(csv_data.encode("utf-8")), "transactions.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["rows"], 1)

    def test_missing_required_column(self):
        csv_data = (
            "transaction_id,amount,timestamp\n"
            "tx_1,10.50,2025-03-01T10:30:00\n"
        )
        response = self.client.post(
            "/api/upload",
            data={"file": (io.BytesIO(csv_data.encode("utf-8")), "transactions.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        body = response.get_json()
        self.assertEqual(body["status"], "error")
        self.assertIn("merchant", body["missing_columns"])

    def test_wrong_file_type(self):
        response = self.client.post(
            "/api/upload",
            data={"file": (io.BytesIO(b"hello"), "notes.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()