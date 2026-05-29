"""Modulo app/integrations/rss_reader.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


class RSSReader:
    """Le feeds RSS usando feedparser quando a dependencia esta instalada."""

    def read(self, url: str, limit: int = 20) -> list[dict[str, Any]]:
        """Executa a rotina read deste modulo."""
        try:
            import feedparser
        except ImportError as exc:
            raise RuntimeError("feedparser nao esta instalado.") from exc

        parsed = feedparser.parse(url)
        items: list[dict[str, Any]] = []
        for entry in parsed.entries[:limit]:
            published = None
            if getattr(entry, "published_parsed", None):
                published = datetime(*entry.published_parsed[:6], tzinfo=UTC).isoformat()
            items.append(
                {
                    "title": getattr(entry, "title", ""),
                    "source": getattr(parsed.feed, "title", "") or url,
                    "url": getattr(entry, "link", ""),
                    "published_at": published,
                    "summary": getattr(entry, "summary", ""),
                    "raw_content": getattr(entry, "summary", ""),
                }
            )
        return items
