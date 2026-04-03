class RiskScore:
    def __init__(self, score_id, transaction_id, risk_score, explanation=""):
        self.score_id = score_id
        self.transaction_id = transaction_id
        self.risk_score = risk_score
        self.explanation = explanation

    def to_dict(self):
        return {
            "score_id": self.score_id,
            "transaction_id": self.transaction_id,
            "risk_score": self.risk_score,
            "explanation": self.explanation,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            score_id=data.get("score_id"),
            transaction_id=data.get("transaction_id"),
            risk_score=data.get("risk_score"),
            explanation=data.get("explanation", ""),
        )
