"""Modulo tests/test_filter_score.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from datetime import timedelta

from app.collectors.base import BaseCollector
from app.core.utils import now_in_timezone
from app.core.config import get_app_config
from app.core.http import ResilientHttpClient
from app.domain.models import JobRecord
from app.services.filter_engine import FilterEngine
from app.services.score_engine import ScoreEngine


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
        title="Analista de Suporte N2 Pleno",
        company_name="Empresa Brasil Tech",
        detail_url="https://example.com/jobs/1",
        description_text="Vaga remota para Brasil com suporte ERP, atendimento tecnico e requisitos em portugues.",
        published_at=now - timedelta(hours=2),
        work_model="Remoto",
        location_text="Brasil",
        remote_br=True,
        brazil_context=True,
        language_context="pt-BR",
    )
    collector.http_client.close()
    return job.model_copy(update=overrides)


def test_filter_engine_accepts_target_job() -> None:
    """Valida o comportamento esperado para filter engine accepts target job."""
    engine = FilterEngine(get_app_config())
    job = build_job()

    decision = engine.evaluate(job)

    assert decision.is_valid is True
    assert "Suporte N2" in decision.matched_keywords or "Analista de Suporte" in decision.matched_keywords


def test_score_engine_assigns_expected_bonus() -> None:
    """Valida o comportamento esperado para score engine assigns expected bonus."""
    filter_engine = FilterEngine(get_app_config())
    score_engine = ScoreEngine(get_app_config())
    job = filter_engine.apply(build_job())

    scored = score_engine.score(job)

    assert scored.score >= 8
    rule_ids = {item.rule_id for item in scored.score_breakdown}
    assert {"recent_24h", "remote_br", "target_seniority", "low_competition"} <= rule_ids
