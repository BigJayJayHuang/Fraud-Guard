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

    Returns a DataFrame with:
    - is_anomaly
    - anomaly_score
    - anomaly_reason
    """
    if df.empty:
        return df.copy()

    validate_transaction_dataframe(df)

    result_df = df.copy()

    # Convert types
    result_df["timestamp"] = pd.to_datetime(result_df["timestamp"], errors="coerce")
    result_df["amount"] = pd.to_numeric(result_df["amount"], errors="coerce")

    # Drop rows with invalid critical fields
    result_df = result_df.dropna(
        subset=["transaction_id", "timestamp", "account_id", "amount"]
    )

    if result_df.empty:
        return result_df

    # Initialize output columns
    result_df["is_anomaly"] = False
    result_df["anomaly_score"] = 0.0
    result_df["anomaly_reason"] = "Normal transaction"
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
            similar_amount = abs(curr["amount"] - prev["amount"]) / abs(prev["amount"]) <= 0.05

        days_diff = (curr["timestamp"] - prev["timestamp"]).days
        weekly_like = 6 <= days_diff <= 8
        monthly_like = 28 <= days_diff <= 31

        if same_account and same_merchant and similar_amount and (weekly_like or monthly_like):
            recurring_mask.loc[sorted_df.index[i]] = True

    reasons = []
    scores = []

    for idx, row in result_df.iterrows():
        row_reasons = []
        row_score = 0.0

        if high_amount_mask.loc[idx]:
            row_reasons.append("High transaction amount")
            row_score += float(max(row["amount_score"], 1.0))

        if unusual_hour_mask.loc[idx]:
            row_reasons.append("Unusual transaction hour")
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

    result_df["anomaly_reason"] = reasons
    result_df["anomaly_score"] = scores
    result_df["is_anomaly"] = result_df["anomaly_score"] > 0
    result_df.loc[recurring_mask, "is_recurring"] = True
    result_df.loc[recurring_mask, "is_anomaly"] = False
    result_df.loc[recurring_mask, "anomaly_reason"] = "Recurring transaction"

    # Keep useful output, remove helper column
    result_df = result_df.drop(columns=["amount_score"], errors="ignore")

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
        include_all: if True, include all transactions; otherwise include only anomalies

    Returns:
        A JSON-serializable dict ready for Flask jsonify().
    """
    result_df = detect_fraud(df)

    if result_df.empty:
        return {
            "summary": {
                "total": 0,
                "anomaly_count": 0,
                "anomaly_rate": 0.0,
            },
            "results": [],
        }

    # ensure JSON-friendly types
    if "timestamp" in result_df.columns:
        result_df["timestamp"] = pd.to_datetime(result_df["timestamp"], errors="coerce")
        result_df["timestamp"] = result_df["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%S")

    # choose which rows to return
    output_df = result_df if include_all else result_df[result_df["is_anomaly"]]

    # columns we want the endpoint to return (stable contract for Jason)
    cols = [
        "transaction_id",
        "timestamp",
        "account_id",
        "amount",
        "transaction_type",
        "merchant",
        "is_anomaly",
        "anomaly_score",
        "anomaly_reason",
    ]
    existing_cols = [c for c in cols if c in output_df.columns]
    records = output_df[existing_cols].to_dict(orient="records")

    total = int(len(result_df))
    anomaly_count = int(result_df["is_anomaly"].sum()) if "is_anomaly" in result_df.columns else 0
    anomaly_rate = round((anomaly_count / total), 4) if total > 0 else 0.0

    return {
        "summary": {
            "total": total,
            "anomaly_count": anomaly_count,
            "anomaly_rate": anomaly_rate,
        },
        "results": records,
    }


def detect_fraud_and_format_from_csv(file_path: str, include_all: bool = False) -> dict:
    """
    Load a CSV file, run fraud detection, and format output for the /detect endpoint.
    """
    df = pd.read_csv(file_path)
    return detect_fraud_and_format(df, include_all=include_all)
