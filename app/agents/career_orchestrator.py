"""Modulo app/agents/career_orchestrator.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents.job_fit_agent import JobFitAgent
from app.agents.linkedin_content_agent import LinkedInContentAgent
from app.agents.news_intelligence_agent import NewsIntelligenceAgent
from app.agents.recruiter_strategy_agent import RecruiterStrategyAgent


class CareerOrchestrator:
    """Coordinates opportunity, news, content and networking agents."""

    name = "career_orchestrator"

    def __init__(
        self,
        job_fit_agent: JobFitAgent | None = None,
        content_agent: LinkedInContentAgent | None = None,
        news_agent: NewsIntelligenceAgent | None = None,
        recruiter_agent: RecruiterStrategyAgent | None = None,
    ) -> None:
        """Funcao interna que apoia career_orchestrator em init."""
        self.job_fit_agent = job_fit_agent or JobFitAgent()
        self.content_agent = content_agent or LinkedInContentAgent()
        self.news_agent = news_agent or NewsIntelligenceAgent()
        self.recruiter_agent = recruiter_agent or RecruiterStrategyAgent()

    def process_job(self, job: Any, profile: dict[str, Any], search_config: dict[str, Any] | None = None) -> dict[str, Any]:
        """Executa a rotina process job deste modulo."""
        analysis = self.job_fit_agent.analyze(job, profile, search_config)
        content = None
        recruiter = None
        if analysis.score >= 70:
            content = self.content_agent.generate(
                profile=profile,
                source_type="job",
                topic=getattr(job, "title", None) or job.get("title", "vaga aderente"),
                context=analysis.resumo_para_usuario,
                origin=f"job:{analysis.job_id}",
            )
            recruiter = self.recruiter_agent.suggest(
                profile=profile,
                company=getattr(job, "company_name", None) or job.get("company_name", ""),
                role=getattr(job, "title", None) or job.get("title", ""),
                reason=analysis.motivo,
            )
        return {
            "analysis": analysis,
            "content": content,
            "recruiter": recruiter,
            "manual_approval_required": True,
        }

    def process_news(
        self,
        news: dict[str, Any],
        profile: dict[str, Any],
        search_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Executa a rotina process news deste modulo."""
        intelligence = self.news_agent.classify(news, profile, search_config)
        content = None
        if intelligence.relevance_score >= 70:
            content = self.content_agent.generate(
                profile=profile,
                source_type="news",
                topic=intelligence.title,
                context=f"{intelligence.summary}\n{intelligence.profile_connection}\n{intelligence.market_impact}",
                origin=f"news:{intelligence.news_id}",
            )
        return {
            "intelligence": intelligence,
            "content": content,
            "manual_approval_required": True,
        }

    def process_manual_topic(self, topic: str, profile: dict[str, Any], context: str = "") -> dict[str, Any]:
        """Executa a rotina process manual topic deste modulo."""
        content = self.content_agent.generate(
            profile=profile,
            source_type="manual",
            topic=topic,
            context=context or topic,
            origin="manual_topic",
        )
        return {"content": content, "manual_approval_required": True}
