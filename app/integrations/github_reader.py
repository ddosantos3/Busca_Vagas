"""Modulo app/integrations/github_reader.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any


class GitHubReader:
    """Ponto de extensao para futura coleta de sinais publicos do GitHub."""

    def collect_repository_signals(self, repository_url: str) -> dict[str, Any]:
        """coleta dados externos e normaliza o resultado para o sistema."""
        return {
            "repository_url": repository_url,
            "status": "manual_reference",
            "summary": "Leitura GitHub preparada para futura integracao oficial ou API publica.",
        }
