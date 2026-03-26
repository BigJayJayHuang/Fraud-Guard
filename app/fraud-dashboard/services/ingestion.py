from __future__ import annotations

import csv
import io
from dataclasses import dataclass


@dataclass
class IngestionResult:
    rows: int
    columns: list[str]
    preview: list[dict]


def parse_csv(file_storage) -> IngestionResult:
    file_storage.stream.seek(0)
    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("The uploaded file is empty.")

    try:
        decoded_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV file must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(decoded_text))
    columns = reader.fieldnames
    if not columns:
        raise ValueError("CSV file is missing a header row.")

    rows = list(reader)
    if not rows:
        raise ValueError("The uploaded CSV has no rows.")

    return IngestionResult(
        rows=len(rows),
        columns=[str(column) for column in columns],
        preview=rows[:5],
    )