import pandas as pd


def prepare_features(input_path="data/sample/creditcard_sample.csv",
                     output_path="data/features.csv"):
    df = pd.read_csv(input_path)

    features = pd.DataFrame()

    features["amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0)

    # Kaggle creditcard dataset uses Time = seconds elapsed
    # convert to hour-of-day approximately
    features["hour"] = ((pd.to_numeric(df["Time"], errors="coerce").fillna(0) // 3600) % 24).astype(int)

    # sample file has no transaction_type, so create a simple placeholder encoded column
    features["transaction_type_encoded"] = 0

    features = features.dropna()
    features.to_csv(output_path, index=False)

    print("features.csv saved")
    print(features.head())
    print(features.dtypes)
    print(features.shape)


if __name__ == "__main__":
    prepare_features()
