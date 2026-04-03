class Dataset:
    def __init__(self, dataset_id, name, file_path, uploaded_by, row_count=0):
        self.dataset_id = dataset_id
        self.name = name
        self.file_path = file_path
        self.uploaded_by = uploaded_by
        self.row_count = row_count

    def to_dict(self):
        return {
            "dataset_id": self.dataset_id,
            "name": self.name,
            "file_path": self.file_path,
            "uploaded_by": self.uploaded_by,
            "row_count": self.row_count,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            dataset_id=data.get("dataset_id"),
            name=data.get("name"),
            file_path=data.get("file_path"),
            uploaded_by=data.get("uploaded_by"),
            row_count=data.get("row_count", 0),
        )
