"""Modulo app/agents/news_intelligence_agent.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents._utils import clamp_score, make_summary, matched_terms, recent_bonus, risk_from_text, split_terms, text_blob
from app.ai.schemas import NewsIntelligenceResult, NewsRecommendation


class NewsIntelligenceAgent:
    """Classifies news and trends against a professional profile."""

    name = "news_intelligence_agent"

    def classify(
        self,
        news: dict[str, Any],
        profile: dict[str, Any],
        job_search_config: dict[str, Any] | None = None,
    ) -> NewsIntelligenceResult:
        """classifica classify usando as regras do dominio."""
        title = str(news.get("title") or "")
        source = str(news.get("source") or "")
        url = str(news.get("url") or "")
        content = text_blob(title, news.get("summary"), news.get("raw_content"))
        profile_terms = split_terms(profile.get("area")) + split_terms(profile.get("target_segments"))
        profile_terms += split_terms(profile.get("technologies")) + split_terms(profile.get("primary_skills"))
        job_terms = split_terms((job_search_config or {}).get("keywords")) + split_terms((job_search_config or {}).get("desired_roles"))

        score = 0
        profile_matches = matched_terms(profile_terms, content)
        job_matches = matched_terms(job_terms, content)

        if profile_matches:
            score += 30
        if job_matches:
            score += 25
        if any(term in content.lower() for term in ["impacto", "tendencia", "mercado", "automacao", "ia", "dados", "carreira"]):
            score += 20
        if recent_bonus(news.get("published_at")):
            score += 15
        if source and any(trusted in source.lower() for trusted in ["github", "openai", "microsoft", "google", "aws", "rss", "blog", "official"]):
            score += 10

        risk = risk_from_text(content)
        if risk == "alto":
            score -= 20
        clickbait_markers = ["voce nao vai acreditar", "chocou", "viral", "imperdivel", "segredo"]
        if any(marker in content.lower() for marker in clickbait_markers):
            score -= 30

        score = clamp_score(score)
        if score >= 85:
            recommendation = NewsRecommendation.PRIORIDADE_PUBLICACAO
        elif score >= 70:
            recommendation = NewsRecommendation.GERAR_POST
        elif score >= 50:
            recommendation = NewsRecommendation.GUARDAR_REFERENCIA
        else:
            recommendation = NewsRecommendation.DESCARTAR

        post_draft = ""
        if score >= 70:
            post_draft = (
                f"{title}\n\n"
                f"Resumo pratico: {make_summary(str(news.get('summary') or news.get('raw_content') or ''), limit=320)}\n\n"
                "Minha leitura: o valor esta em conectar a tendencia com problemas reais, dados e execucao.\n\n"
                "Antes de adotar qualquer novidade, vale perguntar: que processo melhora, que risco reduz e que decisao fica melhor?"
            )

        return NewsIntelligenceResult(
            news_id=str(news.get("id") or news.get("url") or ""),
            title=title,
            source=source,
            url=url,
            summary=make_summary(str(news.get("summary") or news.get("raw_content") or ""), limit=500),
            market_impact="Pode indicar mudanca relevante de mercado." if score >= 70 else "Impacto ainda limitado para o perfil.",
            profile_connection=(
                f"Conecta com {', '.join(profile_matches[:5])}."
                if profile_matches
                else "Conexao fraca com o perfil profissional selecionado."
            ),
            relevance_score=score,
            risk_level=risk,
            recommendation=recommendation,
            post_draft=post_draft,
        )
