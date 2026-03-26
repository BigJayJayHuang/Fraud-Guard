from __future__ import annotations

from typing import Iterable


def allowed_file(filename: str, allowed_extensions: Iterable[str]) -> bool:
    return bool(filename) and "." in filename and filename.rsplit(".", 1)[1].lower() in set(allowed_extensions)


def validate_required_columns(actual_columns: list[str], required_columns: list[str]) -> list[str]:
    actual_set = set(actual_columns)
    return [column for column in required_columns if column not in actual_set]