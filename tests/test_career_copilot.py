"""Modulo tests/test_career_copilot.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from app.agents.job_fit_agent import JobFitAgent
from app.agents.news_intelligence_agent import NewsIntelligenceAgent
from app.collectors.base import BaseCollector
from app.core.config import get_app_config
from app.core.http import ResilientHttpClient
from app.core.utils import now_in_timezone
from app.domain.models import JobRecord
from app.repositories.sqlite import SQLiteRepository
from app.services.approval_service import ApprovalService
from app.services.content_pipeline import ContentPipeline
from app.services.news_pipeline import NewsPipeline
from app.services.opportunity_pipeline import OpportunityPipeline
from app.services.profile_service import ProfileService


class DummyCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte DummyCollector."""
    source_name = "geekhunter"

    def collect_jobs(self) -> list[JobRecord]:
        """coleta dados externos e normaliza o resultado para o sistema."""
        return []


def build_job(**overrides) -> JobRecord:
    """monta job a partir dos dados disponiveis."""
    config = get_app_config()
    collector = DummyCollector(config, config.source_by_name("geekhunter"), ResilientHttpClient())
    now = now_in_timezone(config.app.default_timezone)
    job = collector.build_job(
        title=overrides.pop("title", "Desenvolvedor Python Backend"),
        company_name=overrides.pop("company_name", "SaaS Brasil"),
        detail_url=overrides.pop("detail_url", "https://example.com/jobs/career"),
        description_text=overrides.pop(
            "description_text",
            "Vaga remota com Python, FastAPI, SQL Server, APIs, SaaS, RAG, chatbots e automacao.",
        ),
        published_at=overrides.pop("published_at", now - timedelta(hours=2)),
        work_model=overrides.pop("work_model", "Remoto"),
        location_text=overrides.pop("location_text", "Brasil"),
        remote_br=overrides.pop("remote_br", True),
        brazil_context=overrides.pop("brazil_context", True),
        language_context=overrides.pop("language_context", "pt-BR"),
        seniority=overrides.pop("seniority", "Pleno"),
    )
    collector.http_client.close()
    return job.model_copy(update=overrides)


def repository(tmp_path: Path) -> SQLiteRepository:
    """Executa a rotina repository deste modulo."""
    return SQLiteRepository(db_path=str(tmp_path / "career.db"))


def test_professional_profile_crud(tmp_path: Path) -> None:
    """Valida o comportamento esperado para professional profile crud."""
    repo = repository(tmp_path)
    service = ProfileService(repo)

    profile = service.create_profile({"name": "Maria - Financeiro", "area": "Financeiro", "primary_skills": "Excel, contas a pagar"})

    assert profile["id"] > 0
    assert any(item["name"] == "Maria - Financeiro" for item in service.list_profiles())


def test_job_search_config_crud(tmp_path: Path) -> None:
    """Valida o comportamento esperado para job search config crud."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()

    config = repo.create_job_search_config(
        {
            "profile_id": profile["id"],
            "name": "Backend IA",
            "keywords": "Python, FastAPI, RAG",
            "min_score_for_ai": 70,
        }
    )

    assert config["name"] == "Backend IA"
    assert repo.list_job_search_configs(profile_id=profile["id"])[0]["min_score_for_ai"] == 70


def test_job_analysis_returns_valid_schema(tmp_path: Path) -> None:
    """Valida o comportamento esperado para job analysis returns valid schema."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    job = build_job()

    result = JobFitAgent().analyze(job, profile)

    assert result.job_id == job.job_hash
    assert 0 <= result.score <= 100
    assert result.nivel_aderencia in {"baixa", "media", "alta", "excelente"}


def test_low_fit_job_is_classified_correctly(tmp_path: Path) -> None:
    """Valida o comportamento esperado para low fit job is classified correctly."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    job = build_job(
        title="Atendente de Call Center Junior",
        company_name="BPO Voz",
        description_text="Atendimento receptivo em call center presencial para SAC.",
        work_model="Presencial",
        location_text="Curitiba",
        seniority="Junior",
    )

    result = JobFitAgent().analyze(job, profile)

    assert result.score < 40
    assert result.nivel_aderencia == "baixa"
    assert result.acao_recomendada == "descartar"


def test_high_fit_job_generates_recommendation_and_draft(tmp_path: Path) -> None:
    """Valida o comportamento esperado para high fit job generates recommendation and draft."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    job = build_job()
    repo.upsert_job(job)

    result = OpportunityPipeline(repo).analyze_job(job.job_hash, profile["id"])

    assert result["analysis"]["score"] >= 70
    assert result["analysis"]["recommended_action"] == "candidatar"
    assert result["content_draft"]["status"] == "DRAFT"


def test_irrelevant_news_is_discarded(tmp_path: Path) -> None:
    """Valida o comportamento esperado para irrelevant news is discarded."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    news = {
        "id": "n1",
        "title": "Celebridade viraliza com danca",
        "source": "portal generico",
        "summary": "Voce nao vai acreditar no segredo que viralizou.",
        "raw_content": "Assunto sem relacao profissional.",
    }

    result = NewsIntelligenceAgent().classify(news, profile)

    assert result.relevance_score < 50
    assert result.recommendation == "descartar"


def test_relevant_news_generates_draft(tmp_path: Path) -> None:
    """Valida o comportamento esperado para relevant news generates draft."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    news = repo.create_news_item(
        {
            "profile_id": profile["id"],
            "title": "OpenAI publica novidades para automacao com RAG",
            "source": "OpenAI official blog",
            "summary": "IA, RAG, Python, SaaS, suporte tecnico e automacao aparecem como tendencia de mercado.",
            "raw_content": "A noticia permite opiniao profissional relevante sobre dados, processo e execucao.",
            "published_at": now_in_timezone(get_app_config().app.default_timezone).isoformat(),
        }
    )

    result = NewsPipeline(repo).classify_news(news["id"], profile["id"])

    assert result["intelligence"]["relevance_score"] >= 70
    assert result["content_draft"]["status"] == "DRAFT"


def test_draft_cannot_be_published_without_approval(tmp_path: Path) -> None:
    """Valida o comportamento esperado para draft cannot be published without approval."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    draft = ContentPipeline(repo).generate_manual_draft(profile["id"], "Python em suporte tecnico", "Python, SQL e automacao")

    with pytest.raises(ValueError, match="APPROVED"):
        ApprovalService(repo).publish(draft["id"])


def test_approved_content_can_be_copied_and_logged(tmp_path: Path) -> None:
    """Valida o comportamento esperado para approved content can be copied and logged."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    draft = ContentPipeline(repo).generate_manual_draft(profile["id"], "RAG aplicado", "RAG, chatbots e processos reais")
    approval = ApprovalService(repo)

    approved = approval.approve(draft["id"], actor="tester")
    copied = approval.copy(draft["id"], actor="tester")

    assert approved["status"] == "APPROVED"
    assert copied["draft"]["status"] == "COPIED"
    assert repo.list_publishing_logs(draft["id"])[0]["action"] == "copy"


def test_ai_execution_log_is_created(tmp_path: Path) -> None:
    """Valida o comportamento esperado para ai execution log is created."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()

    ContentPipeline(repo).generate_manual_draft(profile["id"], "SQL para produto", "SQL Server e decisao operacional")

    logs = repo.list_ai_execution_logs()
    assert logs[0]["agent_name"] == "linkedin_content_agent"
    assert logs[0]["prompt_name"] == "post_linkedin.md"


def test_approval_status_transitions(tmp_path: Path) -> None:
    """Valida o comportamento esperado para approval status transitions."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    draft = ContentPipeline(repo).generate_manual_draft(profile["id"], "FastAPI", "APIs e backend")
    approval = ApprovalService(repo)

    review = approval.transition(draft["id"], "REVIEW", actor="tester")
    approved = approval.approve(draft["id"], actor="tester")

    assert review["status"] == "REVIEW"
    assert approved["status"] == "APPROVED"


def test_linkedin_automation_requires_manual_approval(tmp_path: Path) -> None:
    """Valida o comportamento esperado para linkedin automation requires manual approval."""
    repo = repository(tmp_path)
    profile = repo.get_default_profile()
    draft = ContentPipeline(repo).generate_manual_draft(profile["id"], "Networking tecnico", "Mensagem sugerida apenas manual")

    with pytest.raises(ValueError, match="APPROVED"):
        ApprovalService(repo).copy(draft["id"])


def test_multi_profile_configs_work(tmp_path: Path) -> None:
    """Valida o comportamento esperado para multi profile configs work."""
    repo = repository(tmp_path)
    service = ProfileService(repo)
    finance = service.create_profile({"name": "Joao - Financeiro", "area": "Financeiro", "primary_skills": "Excel, BI"})
    admin = service.create_profile({"name": "Ana - Administrativo", "area": "Administrativo", "primary_skills": "Rotinas, atendimento"})

    repo.create_job_search_config({"profile_id": finance["id"], "name": "Financeiro", "keywords": "analista financeiro"})
    repo.create_job_search_config({"profile_id": admin["id"], "name": "Administrativo", "keywords": "assistente administrativo"})

    assert len(repo.list_job_search_configs(profile_id=finance["id"])) == 1
    assert len(repo.list_job_search_configs(profile_id=admin["id"])) == 1


def test_search_is_not_limited_to_tech_profile(tmp_path: Path) -> None:
    """Valida o comportamento esperado para search is not limited to tech profile."""
    repo = repository(tmp_path)
    profile = ProfileService(repo).create_profile(
        {
            "name": "Ana - Administrativo",
            "area": "Administrativo",
            "desired_roles": "Assistente Administrativo",
            "primary_skills": "Rotinas administrativas, Excel, organizacao, atendimento interno",
            "target_segments": "administrativo",
            "work_model": "Presencial",
            "positive_keywords": "documentos, planilhas, atendimento interno",
        }
    )
    job = build_job(
        title="Assistente Administrativo",
        company_name="Empresa de Servicos",
        description_text=(
            "Vaga presencial para rotinas administrativas, Excel, organizacao, atendimento interno, documentos e planilhas."
        ),
        work_model="Presencial",
        location_text="Sao Paulo",
        seniority="Pleno",
    )

    result = JobFitAgent().analyze(job, profile)

    assert result.score >= 70
    assert result.acao_recomendada == "candidatar"
