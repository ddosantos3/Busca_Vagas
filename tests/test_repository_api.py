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
from app.repositories.sqlite import SQLiteRepository
from app.services.analytics import AnalyticsService


class DummyCollector(BaseCollector):
    source_name = "geekhunter"

    def collect_jobs(self):
        return []


class PipelineStub:
    def is_running(self) -> bool:
        return False

    def run_async(self, trigger: str = "manual") -> str:
        return "stub-run"

    def reprocess_existing(self, run_id: str | None = None) -> int:
        return 1


def seed_job(repository: SQLiteRepository) -> None:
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
