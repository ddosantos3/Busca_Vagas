"""Modulo app/integrations/manual_importer.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any


class ManualImporter:
    """Normaliza links, notas e linhas de planilha inseridas manualmente."""

    def normalize_rows(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """normaliza rows para comparacoes consistentes."""
        normalized = []
        for row in rows:
            normalized.append({str(key).strip(): value for key, value in row.items()})
        return normalized
