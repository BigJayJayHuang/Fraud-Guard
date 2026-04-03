class Transaction:
    def __init__(
        self,
        transaction_id,
        user_id,
        merchant,
        amount,
        timestamp,
        is_fraud=False,
        anomaly_score=0.0,
    ):
        self.transaction_id = transaction_id
        self.user_id = user_id
        self.merchant = merchant
        self.amount = amount
        self.timestamp = timestamp
        self.is_fraud = is_fraud
        self.anomaly_score = anomaly_score

    def to_dict(self):
        return {
            "transaction_id": self.transaction_id,
            "user_id": self.user_id,
            "merchant": self.merchant,
            "amount": self.amount,
            "timestamp": self.timestamp,
            "is_fraud": self.is_fraud,
            "anomaly_score": self.anomaly_score,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            transaction_id=data.get("transaction_id"),
            user_id=data.get("user_id"),
            merchant=data.get("merchant"),
            amount=data.get("amount"),
            timestamp=data.get("timestamp"),
            is_fraud=data.get("is_fraud", False),
            anomaly_score=data.get("anomaly_score", 0.0),
        )
