import pandas as pd
import pytest

from app.services.fraud_detection_service import (
    validate_transaction_dataframe,
    detect_fraud,
)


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
    df = pd.DataFrame(
        {
            "transaction_id": ["T001", "T002"],
            "timestamp": ["2026-03-18 10:30:00", "2026-03-18 11:00:00"],
            "account_id": ["A1001", "A1002"],
            "amount": [100.0, 150.0],
            "transaction_type": ["payment", "transfer"],
            "merchant": ["Amazon", "Target"],
        }
    )

    result = detect_fraud(df)

    assert "is_flagged" in result.columns
    assert "z_score" in result.columns
    assert "reason" in result.columns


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