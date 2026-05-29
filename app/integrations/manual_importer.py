from __future__ import annotations

from typing import Any


class ManualImporter:
    """Normalizes manually provided links, notes or spreadsheet-like rows."""

    def normalize_rows(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        normalized = []
        for row in rows:
            normalized.append({str(key).strip(): value for key, value in row.items()})
        return normalized
