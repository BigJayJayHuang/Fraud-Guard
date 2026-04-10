import os
import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest

FEATURES_PATH = "data/features.csv"
MODEL_PATH = "app/models/isolation_forest.pkl"


def train_and_save_model() -> None:
    if not os.path.exists(FEATURES_PATH):
        raise FileNotFoundError(f"Features file not found at {FEATURES_PATH}")

    df = pd.read_csv(FEATURES_PATH)

    if df.empty:
        raise ValueError("features.csv is empty")

    # Keep only numeric columns for Isolation Forest
    numeric_df = df.select_dtypes(include=["number"]).copy()

    if numeric_df.empty:
        raise ValueError("features.csv does not contain numeric columns")

    os.makedirs("app/models", exist_ok=True)

    model = IsolationForest(
        contamination=0.05,
        random_state=42,
    )

    model.fit(numeric_df)
    joblib.dump(model, MODEL_PATH)

    print(f"Model trained on shape {numeric_df.shape} and saved to {MODEL_PATH}")


if __name__ == "__main__":
    train_and_save_model()