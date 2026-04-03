class UserRepository:
    def __init__(self):
        self.users = {}

    def create(self, user):
        self.users[user.user_id] = user
        return user

    def get_by_id(self, user_id):
        return self.users.get(user_id)

    def get_all(self):
        return list(self.users.values())

    def update(self, user_id, updated_user):
        if user_id in self.users:
            self.users[user_id] = updated_user
            return updated_user
        return None

    def delete(self, user_id):
        return self.users.pop(user_id, None)
