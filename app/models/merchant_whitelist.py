class MerchantWhitelist:
    def __init__(self, user_id, merchant_name, added_at=None):
        self.user_id = user_id
        self.merchant_name = merchant_name
        self.added_at = added_at

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "merchant_name": self.merchant_name,
            "added_at": self.added_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            user_id=data.get("user_id"),
            merchant_name=data.get("merchant_name"),
            added_at=data.get("added_at"),
        )
