from __future__ import annotations

from typing import Any

from app.integrations.rss_reader import RSSReader


class NewsSourceReader:
    """Dispatches allowed news source configs to concrete readers."""

    def __init__(self, rss_reader: RSSReader | None = None) -> None:
        self.rss_reader = rss_reader or RSSReader()

    def collect(self, source_config: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
        source_type = str(source_config.get("source_type") or "").lower()
        url = str(source_config.get("url") or "").strip()
        if not url:
            return []
        if source_type == "rss":
            return self.rss_reader.read(url, limit=limit)
        if source_type in {"url manual", "manual", "url"}:
            return [
                {
                    "title": source_config.get("name") or url,
                    "source": source_config.get("name") or "manual",
                    "url": url,
                    "summary": source_config.get("notes") or "",
                    "raw_content": source_config.get("notes") or "",
                }
            ]
        return []
