"""Modulo app/services/news_pipeline.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents.career_orchestrator import CareerOrchestrator
from app.integrations.news_sources import NewsSourceReader
from app.repositories.sqlite import SQLiteRepository


class NewsPipeline:
    """Pipeline que orquestra etapas de NewsPipeline."""
    def __init__(
        self,
        repository: SQLiteRepository,
        orchestrator: CareerOrchestrator | None = None,
        source_reader: NewsSourceReader | None = None,
    ) -> None:
        """Funcao interna que apoia news_pipeline em init."""
        self.repository = repository
        self.orchestrator = orchestrator or CareerOrchestrator()
        self.source_reader = source_reader or NewsSourceReader()

    def classify_news(self, news_id: int, profile_id: int, search_config_id: int | None = None) -> dict[str, Any]:
        """classifica classify news usando as regras do dominio."""
        news = self.repository.get_news_item(news_id)
        profile = self.repository.get_professional_profile(profile_id)
        if not news:
            raise ValueError("Noticia nao encontrada.")
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        search_config = self.repository.get_job_search_config(search_config_id) if search_config_id else None
        result = self.orchestrator.process_news(news, profile, search_config)
        intelligence = result["intelligence"]
        updated = self.repository.update_news_item(
            news_id,
            {
                "profile_id": profile_id,
                "summary": intelligence.summary,
                "relevance_score": intelligence.relevance_score,
                "risk_level": intelligence.risk_level,
                "market_impact": intelligence.market_impact,
                "profile_connection": intelligence.profile_connection,
                "recommendation": intelligence.recommendation.value,
                "status": "RELEVANT" if intelligence.relevance_score >= 70 else "REFERENCE" if intelligence.relevance_score >= 50 else "DISCARDED",
            },
        )
        self.repository.log_ai_execution(
            {
                "agent_name": "news_intelligence_agent",
                "profile_id": profile_id,
                "input_reference": str(news_id),
                "prompt_name": "noticia_segmento.md",
                "model": "heuristic",
                "status": "success",
            }
        )
        draft = None
        if result.get("content"):
            content = result["content"]
            draft = self.repository.create_content_draft(
                {
                    "profile_id": profile_id,
                    "source_type": "news",
                    "source_id": str(news_id),
                    "platform": "linkedin",
                    "title": content.titulo_interno,
                    "content": content.texto_completo,
                    "short_version": content.versao_curta,
                    "technical_version": content.versao_tecnica,
                    "hashtags": " ".join(content.hashtags),
                    "cta": content.cta,
                    "suggested_image": content.sugestao_imagem,
                    "fixed_comment": content.comentario_fixado_opcional,
                    "risk_level": content.nivel_risco.value,
                    "status": "DRAFT",
                    "origin": content.origem_conteudo,
                    "prompt_name": "post_linkedin.md",
                    "prompt_version": "v1",
                    "created_by": "system",
                }
            )
        return {"news": updated, "content_draft": draft, "intelligence": intelligence.model_dump(mode="json")}

    def collect_from_configured_sources(self, profile_id: int, limit_per_source: int = 10) -> list[dict[str, Any]]:
        """coleta dados externos e normaliza o resultado para o sistema."""
        collected: list[dict[str, Any]] = []
        for source in self.repository.list_source_configs(active_only=True):
            if str(source.get("source_type") or "").lower() not in {"rss", "url manual", "manual", "url"}:
                continue
            for item in self.source_reader.collect(source, limit=limit_per_source):
                saved = self.repository.create_news_item({**item, "profile_id": profile_id})
                collected.append(self.classify_news(saved["id"], profile_id))
        return collected
