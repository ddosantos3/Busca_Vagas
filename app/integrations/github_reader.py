from __future__ import annotations

from typing import Any


class GitHubReader:
    """Placeholder for public GitHub signal collection."""

    def collect_repository_signals(self, repository_url: str) -> dict[str, Any]:
        return {
            "repository_url": repository_url,
            "status": "manual_reference",
            "summary": "Leitura GitHub preparada para futura integracao oficial ou API publica.",
        }
