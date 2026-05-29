"""Modulo tests/test_repository_api.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routes import router
from app.collectors.base import BaseCollector
from app.core.config import get_app_config
from app.core.http import ResilientHttpClient
from app.core.utils import now_in_timezone
from app.domain.enums import RunStatus
from app.domain.models import PipelineRun, RunCounts
from app.repositories.sqlite import SQLiteRepository
from app.services.analytics import AnalyticsService


class DummyCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte DummyCollector."""
    source_name = "geekhunter"

    def collect_jobs(self):
        """coleta dados externos e normaliza o resultado para o sistema."""
        return []


class PipelineStub:
    """Representa PipelineStub dentro da arquitetura do projeto."""
    def __init__(self) -> None:
        """Funcao interna que apoia test_repository_api em init."""
        self.calls: list[dict[str, object]] = []

    def is_running(self) -> bool:
        """verifica se running."""
        return False

    def run(
        self,
        trigger: str = "manual",
        *,
        run_id: str | None = None,
        search_terms: list[str] | None = None,
        source_names: list[str] | None = None,
        apply_analysis: bool = False,
    ) -> PipelineRun:
        """Executa a rotina run deste modulo."""
        self.calls.append(
            {
                "trigger": trigger,
                "run_id": run_id,
                "search_terms": search_terms,
                "source_names": source_names,
                "apply_analysis": apply_analysis,
            }
        )
        resolved_run_id = run_id or "stub-run"
        return PipelineRun(
            run_id=resolved_run_id,
            trigger=trigger,
            started_at=now_in_timezone(get_app_config().app.default_timezone),
            ended_at=now_in_timezone(get_app_config().app.default_timezone),
            status=RunStatus.SUCCESS,
            counts=RunCounts(collected=1, unique_jobs=1, valid_jobs=1, exported_jobs=1),
            source_results=[
                {
                    "source_name": "linkedin",
                    "source_label": "LinkedIn",
                    "status": "success",
                    "collected_count": 1,
                    "returned_count": 1,
                    "duration_ms": 123,
                    "error_message": None,
                }
            ],
        )

    def reprocess_existing(self, run_id: str | None = None) -> int:
        """Executa a rotina reprocess existing deste modulo."""
        return 1


def seed_job(repository: SQLiteRepository) -> None:
    """Executa a rotina seed job deste modulo."""
    config = get_app_config()
    collector = DummyCollector(config, config.source_by_name("geekhunter"), ResilientHttpClient())
    now = now_in_timezone(config.app.default_timezone)
    job = collector.build_job(
        title="Analista de Suporte N3",
        company_name="Operacao BR",
        detail_url="https://example.com/jobs/123",
        description_text="Vaga remota para Brasil com suporte aplicacional.",
        published_at=now - timedelta(hours=3),
        work_model="Remoto",
        location_text="Brasil",
        remote_br=True,
        brazil_context=True,
        language_context="pt-BR",
    )
    job.is_valid = True
    job.score = 10
    repository.upsert_job(job)
    collector.http_client.close()


def test_jobs_endpoint_returns_seeded_items(tmp_path: Path) -> None:
    """Valida o comportamento esperado para jobs endpoint returns seeded items."""
    repository = SQLiteRepository(db_path=str(tmp_path / "test.db"))
    seed_job(repository)

    app = FastAPI()
    app.state.services = {
        "config": get_app_config(),
        "repository": repository,
        "pipeline": PipelineStub(),
        "analytics": AnalyticsService(repository),
    }
    app.include_router(router)

    client = TestClient(app)
    response = client.get("/api/jobs?valid_only=true")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["title"] == "Analista de Suporte N3"


def test_search_profile_roundtrip_and_engine_scope(tmp_path: Path) -> None:
    """Valida o comportamento esperado para search profile roundtrip and engine scope."""
    repository = SQLiteRepository(db_path=str(tmp_path / "test.db"))
    seed_job(repository)

    excluded_job = repository.get_job("b0gus")
    assert excluded_job is None

    config = get_app_config()
    collector = DummyCollector(config, config.source_by_name("geekhunter"), ResilientHttpClient())
    now = now_in_timezone(config.app.default_timezone)
    rejected = collector.build_job(
        title="Analista Junior de Atendimento",
        company_name="Operacao BR",
        detail_url="https://example.com/jobs/999",
        description_text="Vaga hibrida junior para atendimento receptivo.",
        published_at=now - timedelta(hours=2),
        work_model="Hibrido",
        location_text="Brasil",
        remote_br=False,
        brazil_context=True,
        language_context="pt-BR",
    )
    rejected.is_valid = False
    rejected.filter_reasons = ["Nao atende a modalidade remota configurada."]
    repository.upsert_job(rejected)
    collector.http_client.close()

    app = FastAPI()
    app.state.services = {
        "config": config,
        "repository": repository,
        "pipeline": PipelineStub(),
        "analytics": AnalyticsService(repository),
    }
    app.include_router(router)

    client = TestClient(app)
    saved = client.put("/api/preferences/search-profile", json={"keywords": ["Analista de Suporte", "Service Desk"]})
    assert saved.status_code == 200
    assert saved.json()["keywords"] == ["Analista de Suporte", "Service Desk"]

    profile = client.get("/api/preferences/search-profile")
    assert profile.status_code == 200
    assert profile.json()["keywords"] == ["Analista de Suporte", "Service Desk"]

    approved = client.get("/api/jobs?engine_state=approved")
    excluded = client.get("/api/jobs?engine_state=excluded")
    assert approved.json()["total"] == 1
    assert excluded.json()["total"] == 1


def test_pipeline_run_uses_manual_query_and_selected_sources(tmp_path: Path) -> None:
    """Valida o comportamento esperado para pipeline run uses manual query and selected sources."""
    repository = SQLiteRepository(db_path=str(tmp_path / "test.db"))
    seed_job(repository)
    config = get_app_config()
    pipeline = PipelineStub()

    app = FastAPI()
    app.state.services = {
        "config": config,
        "repository": repository,
        "pipeline": pipeline,
        "analytics": AnalyticsService(repository),
    }
    app.include_router(router)

    client = TestClient(app)
    response = client.post(
        "/api/pipeline/run",
        json={"query": "Analista de Suporte, Service Desk", "sources": ["linkedin", "geekhunter"]},
    )

    assert response.status_code == 200
    assert pipeline.calls[0]["search_terms"] == ["Analista de Suporte", "Service Desk"]
    assert pipeline.calls[0]["source_names"] == ["linkedin", "geekhunter"]
    assert pipeline.calls[0]["apply_analysis"] is False

    payload = response.json()
    assert payload["completed"] is True
    assert payload["run_id"] == "stub-run"
    assert payload["source_results"][0]["source_name"] == "linkedin"

    controls = repository.get_dashboard_search_controls("", config.sources and [source.name for source in config.sources if source.enabled] or [])
    assert controls["query"] == "Analista de Suporte, Service Desk"
    assert controls["sources"] == ["linkedin", "geekhunter"]
    assert controls["last_run_id"] == "stub-run"

    invalid = client.post("/api/pipeline/run", json={"query": "Analista de Suporte", "sources": []})
    assert invalid.status_code == 422
