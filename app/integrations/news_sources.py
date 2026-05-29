"""Modulo app/integrations/news_sources.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.integrations.rss_reader import RSSReader


class NewsSourceReader:
    """Direciona fontes de noticias configuradas para leitores concretos."""

    def __init__(self, rss_reader: RSSReader | None = None) -> None:
        """Funcao interna que apoia news_sources em init."""
        self.rss_reader = rss_reader or RSSReader()

    def collect(self, source_config: dict[str, Any], limit: int = 20) -> list[dict[str, Any]]:
        """coleta dados externos e normaliza o resultado para o sistema."""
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
