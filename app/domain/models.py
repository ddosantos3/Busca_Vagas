"""Declara modelos Pydantic que representam vagas, execucoes e resumo do dashboard."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.domain.enums import ContactStatus, JobStatus, RunStatus


class ScoreBreakdownItem(BaseModel):
    """Representa ScoreBreakdownItem dentro da arquitetura do projeto."""
    rule_id: str
    label: str
    points: int
    evidence: str


class JobRecord(BaseModel):
    """Representa JobRecord dentro da arquitetura do projeto."""
    job_hash: str
    source_name: str
    source_label: str
    source_category: str
    strategic_relevance: str
    company_type: str | None = None
    external_id: str | None = None
    company_name: str
    title: str
    normalized_title: str
    seniority: str | None = None
    employment_type: str | None = None
    work_model: str | None = None
    location_text: str | None = None
    remote_br: bool = False
    brazil_context: bool = False
    language_context: str | None = None
    published_at: datetime | None = None
    collected_at: datetime
    detail_url: str
    apply_url: str | None = None
    public_email: str | None = None
    company_domain: str | None = None
    contact_status: ContactStatus = ContactStatus.NAO_ENCONTRADO
    contact_inference: str | None = None
    recruiter_reference: str | None = None
    score: int = 0
    score_summary: str = ""
    score_breakdown: list[ScoreBreakdownItem] = Field(default_factory=list)
    keywords_matched: list[str] = Field(default_factory=list)
    filter_reasons: list[str] = Field(default_factory=list)
    description_summary: str | None = None
    description_text: str | None = None
    competition_signal: str | None = None
    is_valid: bool = False
    discard_reason: str | None = None
    status: JobStatus = JobStatus.NOVA
    notes: str = ""
    raw_metadata: dict[str, Any] = Field(default_factory=dict)
    first_seen_at: datetime
    last_seen_at: datetime
    last_run_id: str | None = None


class SourceCollectionResult(BaseModel):
    """Contrato de saida estruturada para o resultado de SourceCollectionResult."""
    source_name: str
    status: RunStatus
    jobs: list[JobRecord] = Field(default_factory=list)
    error_message: str | None = None
    collected_count: int = 0
    duration_ms: int = 0


class RunCounts(BaseModel):
    """Representa RunCounts dentro da arquitetura do projeto."""
    collected: int = 0
    unique_jobs: int = 0
    valid_jobs: int = 0
    discarded_jobs: int = 0
    exported_jobs: int = 0
    duplicate_hits: int = 0


class PipelineRun(BaseModel):
    """Representa PipelineRun dentro da arquitetura do projeto."""
    run_id: str
    trigger: str
    started_at: datetime
    ended_at: datetime | None = None
    status: RunStatus = RunStatus.RUNNING
    priority_window: str | None = None
    export_path: str | None = None
    error_message: str | None = None
    counts: RunCounts = Field(default_factory=RunCounts)
    source_results: list[dict[str, Any]] = Field(default_factory=list)


class DashboardSummary(BaseModel):
    """Representa DashboardSummary dentro da arquitetura do projeto."""
    totals: dict[str, int]
    by_source: list[dict[str, Any]]
    by_level: list[dict[str, Any]]
    by_window: list[dict[str, Any]]
    avg_score_by_source: list[dict[str, Any]]
    discard_rates: list[dict[str, Any]]
    top_companies: list[dict[str, Any]]
    recent_heatmap: list[dict[str, Any]]
    timeline: list[dict[str, Any]]
    top_jobs: list[dict[str, Any]]
    latest_runs: list[dict[str, Any]]
    latest_export_path: str | None = None
