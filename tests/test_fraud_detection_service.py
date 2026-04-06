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
def test_detect_fraud_flags_high_amount():
    ids = [f"T{i:03d}" for i in range(1, 21)] + ["T021"]
    timestamps = ["2026-03-18 10:00:00"] * 21
    accounts = [f"A{i:04d}" for i in range(1, 21)] + ["A9999"]
    amounts = [100.0] * 20 + [99999.0]
    df = pd.DataFrame(
        {
            "transaction_id": ids,
            "timestamp": timestamps,
            "account_id": accounts,
            "amount": amounts,
            "transaction_type": ["payment"] * 21,
            "merchant": ["Amazon"] * 21,
        }
    )
    result = detect_fraud(df)
    assert bool(result.iloc[20]["is_flagged"]) is True
    assert "High transaction amount" in result.iloc[20]["reason"]


def test_detect_fraud_flags_high_frequency():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001", "T002", "T003", "T004"],
            "timestamp": ["2026-03-18 10:00:00"] * 4,
            "account_id": ["A1001"] * 4,
            "amount": [100.0, 100.0, 100.0, 100.0],
            "transaction_type": ["payment"] * 4,
            "merchant": ["Amazon"] * 4,
        }
    )
    result = detect_fraud(df)
    assert all(result["is_flagged"] == True)
    assert all(result["reason"].str.contains("High transaction frequency"))


def test_detect_fraud_multiple_rules():
    df = pd.DataFrame(
        {
            "transaction_id": ["T001", "T002", "T003", "T004", "T005"],
            "timestamp": ["2026-03-18 10:00:00"] * 4 + ["2026-03-18 02:00:00"],
            "account_id": ["A1001"] * 4 + ["A1001"],
            "amount": [100.0] * 4 + [9999.0],
            "transaction_type": ["payment"] * 5,
            "merchant": ["Amazon"] * 5,
        }
    )
    result = detect_fraud(df)
    last = result.iloc[4]
    assert bool(last["is_flagged"]) is True
    assert "Unusual transaction hour" in last["reason"]
    assert float(last["z_score"]) >= 1.0


def test_detect_fraud_empty_dataframe():
    df = pd.DataFrame(
        columns=["transaction_id", "timestamp", "account_id",
                 "amount", "transaction_type", "merchant"]
    )
    result = detect_fraud(df)
    assert len(result) == 0


def test_detect_fraud_and_format_returns_correct_structure():
    ids = [f"T{i:03d}" for i in range(1, 21)] + ["T021"]
    timestamps = ["2026-03-18 10:00:00"] * 21
    accounts = [f"A{i:04d}" for i in range(1, 21)] + ["A9999"]
    amounts = [100.0] * 20 + [99999.0]
    df = pd.DataFrame(
        {
            "transaction_id": ids,
            "timestamp": timestamps,
            "account_id": accounts,
            "amount": amounts,
            "transaction_type": ["payment"] * 21,
            "merchant": ["Amazon"] * 21,
        }
    )
    from app.services.fraud_detection_service import detect_fraud_and_format
    result = detect_fraud_and_format(df)
    assert "flagged_rows" in result
    assert "total_transactions" in result
    assert "total_flagged" in result
    assert result["total_transactions"] == 21
    assert result["total_flagged"] >= 1


def test_detect_fraud_and_format_empty():
    df = pd.DataFrame(
        columns=["transaction_id", "timestamp", "account_id",
                 "amount", "transaction_type", "merchant"]
    )
    from app.services.fraud_detection_service import detect_fraud_and_format
    result = detect_fraud_and_format(df)
    assert result["flagged_rows"] == []
    assert result["total_transactions"] == 0
    assert result["total_flagged"] == 0
