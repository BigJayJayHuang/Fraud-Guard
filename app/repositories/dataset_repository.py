class DatasetRepository:
    def __init__(self):
        self.datasets = {}

    def create(self, dataset):
        self.datasets[dataset.dataset_id] = dataset
        return dataset

    def get_by_id(self, dataset_id):
        return self.datasets.get(dataset_id)

    def get_all(self):
        return list(self.datasets.values())

    def update(self, dataset_id, updated_dataset):
        if dataset_id in self.datasets:
            self.datasets[dataset_id] = updated_dataset
            return updated_dataset
        return None

    def delete(self, dataset_id):
        return self.datasets.pop(dataset_id, None)
