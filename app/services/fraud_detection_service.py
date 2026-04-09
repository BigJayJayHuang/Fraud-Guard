import pandas as pd


REQUIRED_COLUMNS = [
    "transaction_id",
    "timestamp",
    "account_id",
    "amount",
    "transaction_type",
    "merchant",
]


def validate_transaction_dataframe(df: pd.DataFrame) -> None:
    """
    Validate whether the input DataFrame contains the required columns.
    Raise ValueError if any required field is missing.
    """
    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")


def detect_fraud(df: pd.DataFrame) -> pd.DataFrame:
    """
    Baseline explainable fraud/anomaly detection.

    Rules:
    1. High transaction amount:
       amount > mean + 3 * std
    2. Unusual transaction hour:
       transaction occurs between 00:00 and 05:00
    3. High frequency anomaly:
       more than 3 transactions from the same account within the same hour
    4. Recurring transaction recognition:
       same account, same merchant, similar amount (±5%), weekly/monthly cadence

    Returns a DataFrame with standardized output fields:
    - is_flagged
    - z_score
    - reason
    - is_recurring
    """
    validate_transaction_dataframe(df)

    if df.empty:
        empty_df = df.copy()
        empty_df["is_flagged"] = pd.Series(dtype="bool")
        empty_df["z_score"] = pd.Series(dtype="float")
        empty_df["reason"] = pd.Series(dtype="object")
        empty_df["is_recurring"] = pd.Series(dtype="bool")
        return empty_df

    result_df = df.copy()

    # Convert critical types
    result_df["timestamp"] = pd.to_datetime(result_df["timestamp"], errors="coerce")
    result_df["amount"] = pd.to_numeric(result_df["amount"], errors="coerce")

    # Drop rows with invalid critical fields
    result_df = result_df.dropna(
        subset=["transaction_id", "timestamp", "account_id", "amount"]
    ).copy()

    if result_df.empty:
        result_df["is_flagged"] = pd.Series(dtype="bool")
        result_df["z_score"] = pd.Series(dtype="float")
        result_df["reason"] = pd.Series(dtype="object")
        result_df["is_recurring"] = pd.Series(dtype="bool")
        return result_df

    # Initialize standardized output columns
    result_df["is_flagged"] = False
    result_df["z_score"] = 0.0
    result_df["reason"] = "Normal transaction"
    result_df["is_recurring"] = False

    # Rule 1: High amount anomaly
    amount_mean = result_df["amount"].mean()
    amount_std = result_df["amount"].std()

    if pd.isna(amount_std) or amount_std == 0:
        amount_threshold = amount_mean
        result_df["amount_score"] = 0.0
    else:
        amount_threshold = amount_mean + 3 * amount_std
        result_df["amount_score"] = (
            (result_df["amount"] - amount_mean) / amount_std
        ).clip(lower=0)

    high_amount_mask = result_df["amount"] > amount_threshold

    # Rule 2: Unusual transaction hour
    result_df["hour"] = result_df["timestamp"].dt.hour
    unusual_hour_mask = result_df["hour"].between(0, 5)

    # Rule 3: High frequency within same hour by same account
    result_df["hour_bucket"] = result_df["timestamp"].dt.floor("h")
    result_df["hourly_transaction_count"] = (
        result_df.groupby(["account_id", "hour_bucket"])["transaction_id"]
        .transform("count")
    )
    high_frequency_mask = result_df["hourly_transaction_count"] > 3

    # Rule 4: Recurring transaction recognition
    recurring_mask = pd.Series(False, index=result_df.index)

    sorted_df = result_df.sort_values(["account_id", "merchant", "timestamp"]).copy()

    for i in range(1, len(sorted_df)):
        curr = sorted_df.iloc[i]
        prev = sorted_df.iloc[i - 1]

        same_account = curr["account_id"] == prev["account_id"]
        same_merchant = curr["merchant"] == prev["merchant"]

        if prev["amount"] == 0:
            similar_amount = curr["amount"] == 0
        else:
            similar_amount = (
                abs(curr["amount"] - prev["amount"]) / abs(prev["amount"]) <= 0.05
            )

        days_diff = (curr["timestamp"] - prev["timestamp"]).days
        weekly_like = 6 <= days_diff <= 8
        monthly_like = 28 <= days_diff <= 31

        if (
            same_account
            and same_merchant
            and similar_amount
            and (weekly_like or monthly_like)
        ):
            recurring_mask.loc[sorted_df.index[i]] = True

    reasons = []
    scores = []

    for idx, row in result_df.iterrows():
        row_reasons = []
        row_score = 0.0

        if high_amount_mask.loc[idx]:
            row_reasons.append(
                f"High transaction amount: {row['amount']:.2f} exceeds threshold {amount_threshold:.2f}"
            )
            row_score += float(max(row["amount_score"], 1.0))

        if unusual_hour_mask.loc[idx]:
            row_reasons.append("Unusual transaction hour (00:00-05:59)")
            row_score += 1.0

        if high_frequency_mask.loc[idx]:
            row_reasons.append("High transaction frequency within one hour")
            row_score += 1.5

        if row_reasons:
            reasons.append("; ".join(row_reasons))
            scores.append(round(row_score, 2))
        else:
            reasons.append("Normal transaction")
            scores.append(0.0)

    result_df["reason"] = reasons
    result_df["z_score"] = scores
    result_df["is_flagged"] = result_df["z_score"] > 0

    # Recurring rows should not be flagged
    result_df.loc[recurring_mask, "is_recurring"] = True
    result_df.loc[recurring_mask, "is_flagged"] = False
    result_df.loc[recurring_mask, "reason"] = "Recurring transaction"
    result_df.loc[recurring_mask, "z_score"] = 0.0

    # Remove helper columns that should not appear in the final response payload
    result_df = result_df.drop(
        columns=[
            "amount_score",
            "hour",
            "hour_bucket",
            "hourly_transaction_count",
        ],
        errors="ignore",
    )

    return result_df


def detect_fraud_from_csv(file_path: str) -> pd.DataFrame:
    """
    Load a CSV file and run baseline fraud detection.
    """
    df = pd.read_csv(file_path)
    return detect_fraud(df)


def detect_fraud_and_format(df: pd.DataFrame, include_all: bool = False) -> dict:
    """
    Run fraud detection and format results for the /detect endpoint.

    Args:
        df: Input transactions dataframe
        include_all: if True, include all transactions; otherwise only flagged rows

    Returns:
        A JSON-serializable dict ready for Flask jsonify().
        Each flagged row contains: transaction_id, amount, merchant,
        timestamp, z_score, reason, is_recurring.
    """
    result_df = detect_fraud(df)

    if result_df.empty:
        return {
            "flagged_rows": [],
            "total_transactions": 0,
            "total_flagged": 0,
        }

    if "timestamp" in result_df.columns:
        result_df["timestamp"] = pd.to_datetime(result_df["timestamp"], errors="coerce")
        result_df["timestamp"] = result_df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    output_df = result_df if include_all else result_df[result_df["is_flagged"]]

    cols = [
        "transaction_id",
        "amount",
        "merchant",
        "timestamp",
        "is_flagged",
        "z_score",
        "reason",
        "is_recurring",
    ]
    existing_cols = [c for c in cols if c in output_df.columns]
    records = output_df[existing_cols].to_dict(orient="records")

    total = int(len(result_df))
    flagged_count = int(result_df["is_flagged"].sum())

    return {
        "flagged_rows": records,
        "total_transactions": total,
        "total_flagged": flagged_count,
    }


def detect_fraud_and_format_from_csv(file_path: str, include_all: bool = False) -> dict:
    """
    Load a CSV file, run fraud detection, and format output for the /detect endpoint.
    """
    df = pd.read_csv(file_path)
    return detect_fraud_and_format(df, include_all=include_all)
