"""Define a classe base e contratos para todos os coletores de vagas."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup

from app.core.config import AppConfig, SourceConfig
from app.core.http import ResilientHttpClient
from app.core.utils import normalize_text, now_in_timezone, stable_job_hash, summarize_text
from app.domain.enums import ContactStatus, RunStatus
from app.domain.models import JobRecord, SourceCollectionResult


class CollectorUnavailableError(RuntimeError):
    """Representa CollectorUnavailableError dentro da arquitetura do projeto."""
    pass


class BaseCollector(ABC):
    """Coletor responsavel por buscar vagas na fonte BaseCollector."""
    source_name: str | None = None

    def __init__(self, app_config: AppConfig, source_config: SourceConfig, http_client: ResilientHttpClient) -> None:
        """Funcao interna que apoia base em init."""
        self.app_config = app_config
        self.source_config = source_config
        self.http_client = http_client
        self.now = now_in_timezone(app_config.app.default_timezone)
        self.source_name = self.source_name or source_config.name
        self.search_terms = list(app_config.search.all_keywords)

    @property
    def timezone(self) -> str:
        """Executa a rotina timezone deste modulo."""
        return self.app_config.app.default_timezone

    def soup(self, html: str) -> BeautifulSoup:
        """Executa a rotina soup deste modulo."""
        return BeautifulSoup(html, "html.parser")

    def build_job(
        self,
        *,
        title: str,
        company_name: str,
        detail_url: str,
        collected_at: datetime | None = None,
        published_at: datetime | None = None,
        description_summary: str | None = None,
        description_text: str | None = None,
        external_id: str | None = None,
        seniority: str | None = None,
        employment_type: str | None = None,
        work_model: str | None = None,
        location_text: str | None = None,
        remote_br: bool = False,
        brazil_context: bool = False,
        language_context: str | None = None,
        apply_url: str | None = None,
        raw_metadata: dict[str, Any] | None = None,
    ) -> JobRecord:
        """monta job a partir dos dados disponiveis."""
        collected_at = collected_at or self.now
        return JobRecord(
            job_hash=stable_job_hash(self.source_name, title, company_name, detail_url, external_id=external_id),
            source_name=self.source_name,
            source_label=self.source_config.label,
            source_category=self.source_config.category,
            strategic_relevance=self.source_config.strategic_relevance,
            company_type=self.source_config.company_type,
            external_id=external_id,
            company_name=company_name,
            title=title,
            normalized_title=normalize_text(title),
            seniority=seniority,
            employment_type=employment_type,
            work_model=work_model,
            location_text=location_text,
            remote_br=remote_br,
            brazil_context=brazil_context,
            language_context=language_context,
            published_at=published_at,
            collected_at=collected_at,
            detail_url=detail_url,
            apply_url=apply_url or detail_url,
            public_email=None,
            company_domain=None,
            contact_status=ContactStatus.NAO_ENCONTRADO,
            description_summary=summarize_text(description_summary or description_text or "", limit=320),
            description_text=description_text,
            first_seen_at=collected_at,
            last_seen_at=collected_at,
            raw_metadata=raw_metadata or {},
        )

    def collect(self) -> SourceCollectionResult:
        """coleta dados externos e normaliza o resultado para o sistema."""
        started = time.perf_counter()
        try:
            jobs = self.collect_jobs()
            status = RunStatus.SUCCESS
            error_message = None
        except CollectorUnavailableError as exc:
            jobs = []
            status = RunStatus.PARTIAL
            error_message = str(exc)
        except Exception as exc:  # noqa: BLE001
            jobs = []
            status = RunStatus.FAILED
            error_message = str(exc)
        duration_ms = int((time.perf_counter() - started) * 1000)
        return SourceCollectionResult(
            source_name=self.source_name,
            status=status,
            jobs=jobs,
            error_message=error_message,
            collected_count=len(jobs),
            duration_ms=duration_ms,
        )

    @abstractmethod
    def collect_jobs(self) -> list[JobRecord]:
        """coleta dados externos e normaliza o resultado para o sistema."""
        raise NotImplementedError

    def set_search_terms(self, search_terms: list[str] | None = None) -> None:
        """define search terms."""
        resolved = search_terms or self.app_config.search.all_keywords
        self.search_terms = [term.strip() for term in resolved if term.strip()]

    def enrich(self, job: JobRecord) -> JobRecord:
        """Executa a rotina enrich deste modulo."""
        return job
