import os
import joblib
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

from app.services.fraud_detection_service import (
    validate_transaction_dataframe,
    detect_fraud,
    detect_fraud_ml,
    detect_fraud_and_format,
    MODEL_PATH,
)


def _make_valid_df():
    return pd.DataFrame(
        {
            "transaction_id": ["T001", "T002", "T003", "T004"],
            "timestamp": [
                "2026-03-18 10:30:00",
                "2026-03-18 02:10:00",
                "2026-03-18 11:00:00",
                "2026-03-18 02:20:00",
            ],
            "account_id": ["A1001", "A1001", "A1002", "A1001"],
            "amount": [120.5, 100.0, 150.0, 9999.0],
            "transaction_type": ["payment", "payment", "transfer", "transfer"],
            "merchant": ["Amazon", "Uber", "Target", "Unknown"],
        }
    )


def _save_dummy_model():
    os.makedirs("app/models", exist_ok=True)
    X_train = pd.DataFrame(
        {
            "amount": [50, 80, 100, 120, 140, 160, 200, 5000],
            "hour": [9, 10, 11, 12, 13, 14, 15, 2],
        }
    )
    model = IsolationForest(contamination=0.05, random_state=42)
    model.fit(X_train)
    joblib.dump(model, MODEL_PATH)


def test_validate_transaction_dataframe_success():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001"],
            "timestamp": ["2026-03-18 10:30:00"],
            "account_id": ["A1001"],
            "amount": [120.5],
            "transaction_type": ["payment"],
            "merchant": ["Amazon"],
        }
    )
    validate_transaction_dataframe(df)


def test_validate_transaction_dataframe_missing_columns():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001"],
            "amount": [120.5],
        }
    )

    with pytest.raises(ValueError):
        validate_transaction_dataframe(df)


def test_detect_fraud_flags_unusual_hour():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001"],
            "timestamp": ["2026-03-18 02:10:00"],
            "account_id": ["A1001"],
            "amount": [100.0],
            "transaction_type": ["payment"],
            "merchant": ["Amazon"],
        }
    )

    result = detect_fraud(df)

    assert len(result) == 1
    assert bool(result.iloc[0]["is_flagged"]) is True
    assert "Unusual transaction hour" in result.iloc[0]["reason"]


def test_detect_fraud_returns_expected_columns():
    result = detect_fraud(_make_valid_df())

    assert "is_flagged" in result.columns
    assert "z_score" in result.columns
    assert "reason" in result.columns
    assert "is_recurring" in result.columns


def test_detect_fraud_normal_transaction():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001"],
            "timestamp": ["2026-03-18 10:30:00"],
            "account_id": ["A1001"],
            "amount": [100.0],
            "transaction_type": ["payment"],
            "merchant": ["Amazon"],
        }
    )

    result = detect_fraud(df)

    assert bool(result.iloc[0]["is_flagged"]) is False
    assert float(result.iloc[0]["z_score"]) == 0.0
    assert result.iloc[0]["reason"] == "Normal transaction"


def test_detect_fraud_ml_normal_input():
    _save_dummy_model()
    df = _make_valid_df()

    result = detect_fraud_ml(df)

    assert "ml_score" in result.columns
    assert "ml_flagged" in result.columns
    assert len(result) == len(df)


def test_detect_fraud_ml_empty_dataframe():
    _save_dummy_model()

    df = pd.DataFrame(
        columns=[
            "transaction_id",
            "timestamp",
            "account_id",
            "amount",
            "transaction_type",
            "merchant",
        ]
    )

    result = detect_fraud_ml(df)

    assert "ml_score" in result.columns
    assert "ml_flagged" in result.columns
    assert result.empty


def test_detect_fraud_and_format_returns_expected_structure():
    _save_dummy_model()
    df = _make_valid_df()

    result = detect_fraud_and_format(df, include_all=True)

    assert "flagged_rows" in result
    assert "total_transactions" in result
    assert "total_flagged" in result
    assert result["total_transactions"] == len(df)

    if result["flagged_rows"]:
        first_row = result["flagged_rows"][0]
        assert "is_flagged" in first_row
        assert "ml_flagged" in first_row
        assert "is_flagged_combined" in first_row
        assert "z_score" in first_row
        assert "ml_score" in first_row
        assert "reason" in first_row