class User:
    def __init__(self, user_id, username, email, trusted_merchants=None):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.trusted_merchants = trusted_merchants or []

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "username": self.username,
            "email": self.email,
            "trusted_merchants": self.trusted_merchants,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            user_id=data.get("user_id"),
            username=data.get("username"),
            email=data.get("email"),
            trusted_merchants=data.get("trusted_merchants", []),
        )
