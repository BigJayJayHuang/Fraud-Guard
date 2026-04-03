class TransactionRepository:
    def __init__(self):
        self.transactions = {}

    def create(self, transaction):
        self.transactions[transaction.transaction_id] = transaction
        return transaction

    def get_by_id(self, transaction_id):
        return self.transactions.get(transaction_id)

    def get_all(self):
        return list(self.transactions.values())

    def get_by_user_id(self, user_id):
        return [
            tx for tx in self.transactions.values()
            if tx.user_id == user_id
        ]

    def update(self, transaction_id, updated_transaction):
        if transaction_id in self.transactions:
            self.transactions[transaction_id] = updated_transaction
            return updated_transaction
        return None

    def delete(self, transaction_id):
        return self.transactions.pop(transaction_id, None)
