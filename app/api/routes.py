"""Define as rotas HTTP do dashboard atual e da area Career Growth Copilot."""

from __future__ import annotations

import csv
from io import BytesIO, StringIO
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response, StreamingResponse
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook
from pydantic import BaseModel

from app.services.approval_service import ApprovalService
from app.services.content_pipeline import ContentPipeline
from app.services.news_pipeline import NewsPipeline
from app.services.opportunity_pipeline import OpportunityPipeline
from app.services.profile_service import ProfileService
from app.services.recruiter_pipeline import RecruiterPipeline

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


class JobUpdatePayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de JobUpdatePayload."""
    status: str | None = None
    notes: str | None = None


class SearchProfilePayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de SearchProfilePayload."""
    keywords: list[str]


class RunPipelinePayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de RunPipelinePayload."""
    query: str | None = None
    sources: list[str] | None = None
    keywords: list[str] | None = None
    persist_profile: bool = False


class CareerProfilePayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de CareerProfilePayload."""
    name: str
    area: str | None = None
    current_role: str | None = None
    desired_roles: str | None = None
    professional_summary: str | None = None
    primary_skills: str | None = None
    secondary_skills: str | None = None
    technologies: str | None = None
    relevant_experiences: str | None = None
    important_projects: str | None = None
    seniority_level: str | None = None
    location: str | None = None
    work_model: str | None = None
    salary_expectation: str | None = None
    languages: str | None = None
    target_segments: str | None = None
    blocked_segments: str | None = None
    communication_tone: str | None = None
    positive_keywords: str | None = None
    negative_keywords: str | None = None
    default_hashtags: str | None = None
    career_goal: str | None = None
    is_active: int = 1
    is_default: int = 0


class JobSearchConfigPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de JobSearchConfigPayload."""
    profile_id: int
    name: str
    keywords: str | None = None
    desired_roles: str | None = None
    location: str | None = None
    work_model: str | None = None
    seniority: str | None = None
    contract_type: str | None = None
    salary_range: str | None = None
    sources: str | None = None
    target_companies: str | None = None
    blocked_companies: str | None = None
    required_technologies: str | None = None
    desired_technologies: str | None = None
    required_words: str | None = None
    excluded_words: str | None = None
    max_results: int = 50
    search_period_days: int = 7
    frequency: str | None = None
    min_score_to_show: int = 50
    min_score_for_ai: int = 70
    is_active: int = 1


class SourceConfigPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de SourceConfigPayload."""
    name: str
    source_type: str
    url: str | None = None
    niche: str | None = None
    country: str | None = None
    language: str | None = None
    frequency: str | None = None
    selector_rule: str | None = None
    requires_api: int = 0
    api_key_env: str | None = None
    daily_limit: int | None = None
    is_active: int = 1
    notes: str | None = None


class AnalyzeJobPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de AnalyzeJobPayload."""
    profile_id: int
    search_config_id: int | None = None


class ManualContentPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de ManualContentPayload."""
    profile_id: int
    topic: str
    context: str | None = None


class NewsPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de NewsPayload."""
    profile_id: int | None = None
    title: str
    source: str | None = None
    url: str | None = None
    published_at: str | None = None
    summary: str | None = None
    raw_content: str | None = None


class RecruiterSuggestionPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de RecruiterSuggestionPayload."""
    profile_id: int
    target_type: str | None = None
    company: str | None = None
    role: str | None = None
    reason: str | None = None


class DraftEditPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de DraftEditPayload."""
    title: str | None = None
    content: str | None = None
    short_version: str | None = None
    technical_version: str | None = None
    hashtags: str | None = None
    cta: str | None = None


class RejectPayload(BaseModel):
    """Contrato de entrada usado pela API para validar dados de RejectPayload."""
    reason: str | None = None


def _services(request: Request):
    """Funcao interna que apoia routes em services."""
    # Servicos ficam em app.state para serem compartilhados entre rotas sem recriacao.
    return request.app.state.services


def _career_service(request: Request, name: str):
    """Funcao interna que apoia routes em career service."""
    services = _services(request)
    repository = services["repository"]
    if name not in services:
        # Criacao tardia facilita testes unitarios e evita dependencias desnecessarias por rota.
        factories = {
            "profile_service": ProfileService,
            "opportunity_pipeline": OpportunityPipeline,
            "content_pipeline": ContentPipeline,
            "news_pipeline": NewsPipeline,
            "approval_service": ApprovalService,
            "recruiter_pipeline": RecruiterPipeline,
        }
        services[name] = factories[name](repository)
    return services[name]


async def _form_payload(request: Request) -> dict[str, Any]:
    """Funcao interna que apoia routes em form payload."""
    form = await request.form()
    payload: dict[str, Any] = {}
    for key, value in form.multi_items():
        if isinstance(value, str):
            payload[key] = value.strip()
        else:
            payload[key] = value
    for checkbox in ["is_active", "is_default", "requires_api", "auto_draft", "allow_emojis"]:
        if checkbox in payload:
            # Checkboxes chegam como texto; o banco usa 0/1 para manter compatibilidade SQLite.
            payload[checkbox] = 1 if str(payload[checkbox]).lower() in {"1", "true", "on", "yes"} else 0
    return payload


def _redirect(path: str) -> RedirectResponse:
    """Funcao interna que apoia routes em redirect."""
    return RedirectResponse(path, status_code=status.HTTP_303_SEE_OTHER)


def _handle_value_error(exc: ValueError) -> None:
    """Funcao interna que apoia routes em handle value error."""
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


def _career_export_records(request: Request, entity: str) -> list[dict[str, Any]]:
    """Funcao interna que apoia routes em career export records."""
    repository = _services(request)["repository"]
    # Allowlist impede que a URL exporte tabelas arbitrarias do SQLite.
    entity_map = {
        "profiles": repository.list_professional_profiles,
        "job_search_configs": repository.list_job_search_configs,
        "source_configs": repository.list_source_configs,
        "news": repository.list_news_items,
        "drafts": repository.list_content_drafts,
        "recruiter_targets": repository.list_recruiter_targets,
        "publishing_logs": repository.list_publishing_logs,
        "ai_logs": repository.list_ai_execution_logs,
        "ai_job_analysis": repository.list_ai_job_analysis,
    }
    if entity not in entity_map:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entidade de exportacao nao encontrada.")
    return entity_map[entity]()


def _records_to_csv(records: list[dict[str, Any]]) -> str:
    """Funcao interna que apoia routes em records to csv."""
    output = StringIO()
    if not records:
        return ""
    writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def _records_to_markdown(records: list[dict[str, Any]]) -> str:
    """Funcao interna que apoia routes em records to markdown."""
    if not records:
        return "| vazio |\n|---|\n"
    headers = list(records[0].keys())
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for record in records:
        values = [str(record.get(header, "")).replace("\n", " ").replace("|", "\\|") for header in headers]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines) + "\n"


def _records_to_xlsx(records: list[dict[str, Any]]) -> BytesIO:
    """Funcao interna que apoia routes em records to xlsx."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "export"
    headers = list(records[0].keys()) if records else ["vazio"]
    sheet.append(headers)
    for record in records:
        sheet.append([record.get(header) for header in headers])
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


def _parse_query_terms(query: str | None) -> list[str]:
    """Funcao interna que apoia routes em parse query terms."""
    if not query:
        return []
    return [term.strip() for term in re.split(r"[\r\n,;]+", query) if term.strip()]


def _normalize_sources(request: Request, source_names: list[str] | None) -> list[str]:
    """Funcao interna que apoia routes em normalize sources."""
    config = _services(request)["config"]
    enabled_sources = {source.name for source in config.sources if source.enabled}
    if source_names is None:
        return [source.name for source in config.sources if source.enabled]
    cleaned = [str(item).strip() for item in source_names if str(item).strip()]
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Selecione ao menos uma fonte para a coleta.",
        )
    invalid_sources = sorted({item for item in cleaned if item not in enabled_sources})
    if invalid_sources:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Fonte invalida informada: {', '.join(invalid_sources)}.",
        )
    return cleaned


def _source_label_map(request: Request) -> dict[str, str]:
    """Funcao interna que apoia routes em source label map."""
    config = _services(request)["config"]
    return {source.name: source.label for source in config.sources}


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Executa a rotina dashboard deste modulo."""
    services = _services(request)
    config = services["config"]
    repository = services["repository"]
    css_asset = Path("app/web/static/css/app.css")
    js_asset = Path("app/web/static/js/dashboard.js")
    default_sources = [source.name for source in config.sources if source.enabled]
    saved_controls = repository.get_dashboard_search_controls(
        default_query=config.search.core_keywords[0] if config.search.core_keywords else "",
        default_sources=default_sources,
    )
    selected_sources = [source for source in saved_controls["sources"] if source in default_sources] or default_sources
    # Renderiza o dashboard legado preservando busca, fontes e cache busting de CSS/JS.
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "project_name": config.app.project_name,
            "sources": [source.model_dump() for source in config.sources],
            "search_query": saved_controls["query"],
            "selected_sources": selected_sources,
            "last_run_id": saved_controls["last_run_id"],
            "assets": {
                "css_version": str(css_asset.stat().st_mtime_ns),
                "js_version": str(js_asset.stat().st_mtime_ns),
            },
        },
    )


@router.get("/health")
def healthcheck(request: Request):
    """Executa a rotina healthcheck deste modulo."""
    pipeline = _services(request)["pipeline"]
    return {"status": "ok", "running": pipeline.is_running()}


@router.get("/api/summary")
def summary(request: Request):
    """Executa a rotina summary deste modulo."""
    return _services(request)["analytics"].summary().model_dump(mode="json")


@router.get("/api/jobs")
def list_jobs(
    request: Request,
    run_id: str | None = None,
    search: str | None = None,
    source: str | None = None,
    min_score: int | None = Query(default=None, ge=0),
    since_hours: int | None = Query(default=None, ge=1, le=336),
    remote_br: bool | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    level: str | None = None,
    company: str | None = None,
    valid_only: bool | None = None,
    engine_state: str | None = Query(default=None, pattern="^(all|approved|excluded)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    sort: str = Query(default="recent_desc"),
):
    """lista registros de jobs."""
    repository = _services(request)["repository"]
    jobs, total = repository.list_jobs(
        run_id=run_id,
        search=search,
        source=source,
        min_score=min_score,
        since_hours=since_hours,
        remote_br=remote_br,
        status=status_filter,
        level=level,
        company=company,
        valid_only=valid_only,
        engine_state=engine_state,
        page=page,
        page_size=page_size,
        sort=sort,
    )
    return {
        "items": [job.model_dump(mode="json") for job in jobs],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


@router.get("/api/jobs/{job_hash}")
def get_job(request: Request, job_hash: str):
    """busca e retorna job."""
    services = _services(request)
    repository = services["repository"]
    job = repository.get_job(job_hash)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vaga nao encontrada.")
    pipeline = services["pipeline"]
    collector_map = getattr(pipeline, "collector_map", {})
    collector_impl = collector_map.get(job.source_name) if collector_map else None
    needs_enrichment = collector_impl and collector_impl.source_config.supports_detail and (
        not job.description_text or not job.company_domain
    )
    if needs_enrichment:
        try:
            job = collector_impl.enrich(job)
            repository.upsert_job(job)
        except Exception:
            pass
    return job.model_dump(mode="json")


@router.patch("/api/jobs/{job_hash}")
def update_job(request: Request, job_hash: str, payload: JobUpdatePayload):
    """atualiza os dados de job."""
    repository = _services(request)["repository"]
    updated = repository.update_job_state(job_hash, status=payload.status, notes=payload.notes)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vaga nao encontrada.")
    return updated.model_dump(mode="json")


@router.get("/api/runs")
def list_runs(request: Request):
    """lista registros de runs."""
    repository = _services(request)["repository"]
    return repository.list_runs()


@router.get("/api/runs/{run_id}/sources")
def list_source_runs(request: Request, run_id: str):
    """lista registros de source runs."""
    repository = _services(request)["repository"]
    source_labels = _source_label_map(request)
    items = []
    for item in repository.list_source_runs(run_id):
        items.append(
            {
                **item,
                "source_label": source_labels.get(item["source_name"], item["source_name"]),
            }
        )
    return items


@router.get("/api/preferences/search-profile")
def get_search_profile(request: Request):
    """busca e retorna search profile."""
    services = _services(request)
    config = services["config"]
    repository = services["repository"]
    return {
        "keywords": repository.get_search_profile(config.search.all_keywords),
        "default_keywords": config.search.all_keywords,
    }


@router.put("/api/preferences/search-profile")
def save_search_profile(request: Request, payload: SearchProfilePayload):
    """salva dados de search profile."""
    services = _services(request)
    repository = services["repository"]
    saved = repository.save_search_profile(payload.keywords)
    return {"keywords": saved}


@router.post("/api/pipeline/run")
def trigger_run(request: Request, payload: RunPipelinePayload | None = None):
    """dispara run a partir de uma acao do usuario."""
    services = _services(request)
    pipeline = services["pipeline"]
    repository = services["repository"]
    if pipeline.is_running():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ja existe uma coleta em andamento.")
    manual_query = payload.query.strip() if payload and payload.query else ""
    # A query digitada pode conter varios termos separados por virgula, quebra de linha ou ponto e virgula.
    keywords = _parse_query_terms(manual_query) if manual_query else (payload.keywords if payload else None)
    selected_sources = _normalize_sources(request, payload.sources if payload else None)
    if payload and payload.query is not None and not keywords:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Digite a vaga que deseja buscar antes de iniciar a coleta.",
        )
    if payload and payload.persist_profile and keywords is not None:
        repository.save_search_profile(keywords)
    run = pipeline.run(
        trigger="manual",
        search_terms=keywords,
        source_names=selected_sources,
        apply_analysis=False,
    )
    if manual_query:
        # Guarda a ultima busca para restaurar a tela quando o usuario recarregar o navegador.
        repository.save_dashboard_search_controls(manual_query, selected_sources, last_run_id=run.run_id)
    jobs, total = repository.list_jobs(run_id=run.run_id, page=1, page_size=200, sort="recent_desc")
    return {
        "run_id": run.run_id,
        "status": run.status.value,
        "completed": True,
        "started_at": run.started_at,
        "ended_at": run.ended_at,
        "counts": run.counts.model_dump(),
        "total": total,
        "items": [job.model_dump(mode="json") for job in jobs],
        "search_terms": keywords,
        "query": manual_query,
        "sources": selected_sources,
        "source_results": run.source_results,
    }


@router.post("/api/pipeline/reprocess")
def reprocess(request: Request, run_id: str | None = None):
    """Executa a rotina reprocess deste modulo."""
    pipeline = _services(request)["pipeline"]
    updated = pipeline.reprocess_existing(run_id=run_id)
    return {"updated": updated}


@router.get("/api/export/latest")
def latest_export(request: Request):
    """Executa a rotina latest export deste modulo."""
    repository = _services(request)["repository"]
    export_path = repository.latest_export_path()
    if not export_path or not Path(export_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhum export disponivel.")
    return FileResponse(export_path, filename=Path(export_path).name)


@router.get("/career", response_class=HTMLResponse)
def career_dashboard(request: Request):
    """Executa a rotina career dashboard deste modulo."""
    repository = _services(request)["repository"]
    profiles = repository.list_professional_profiles()
    return templates.TemplateResponse(
        request,
        "career_dashboard.html",
        {
            "request": request,
            "summary": repository.get_career_dashboard_summary(),
            "profiles": profiles,
            "drafts": repository.list_content_drafts()[:8],
            "news": repository.list_news_items()[:8],
            "targets": repository.list_recruiter_targets()[:8],
        },
    )


@router.get("/career/profiles", response_class=HTMLResponse)
def professional_profiles_page(request: Request):
    """Executa a rotina professional profiles page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "professional_profiles.html",
        {"request": request, "profiles": repository.list_professional_profiles()},
    )


@router.post("/career/profiles")
async def create_professional_profile_form(request: Request):
    """cria um novo registro de professional profile form."""
    payload = await _form_payload(request)
    payload.setdefault("is_active", 1)
    payload.setdefault("is_default", 0)
    try:
        _career_service(request, "profile_service").create_profile(payload)
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/profiles")


@router.post("/career/profiles/{profile_id}/default")
def set_default_profile_form(request: Request, profile_id: int):
    """define default profile form."""
    try:
        _career_service(request, "profile_service").set_default(profile_id)
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/profiles")


@router.get("/career/job-search-config", response_class=HTMLResponse)
def job_search_config_page(request: Request):
    """Executa a rotina job search config page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "job_search_config.html",
        {
            "request": request,
            "profiles": repository.list_professional_profiles(active_only=True),
            "configs": repository.list_job_search_configs(),
        },
    )


@router.post("/career/job-search-config")
async def create_job_search_config_form(request: Request):
    """cria um novo registro de job search config form."""
    payload = await _form_payload(request)
    payload.setdefault("is_active", 1)
    for key in ["profile_id", "max_results", "search_period_days", "min_score_to_show", "min_score_for_ai"]:
        if key in payload and payload[key] != "":
            payload[key] = int(payload[key])
    try:
        _services(request)["repository"].create_job_search_config(payload)
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/job-search-config")


@router.get("/career/source-config", response_class=HTMLResponse)
def source_config_page(request: Request):
    """Executa a rotina source config page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "source_config.html",
        {"request": request, "sources": repository.list_source_configs()},
    )


@router.post("/career/source-config")
async def create_source_config_form(request: Request):
    """cria um novo registro de source config form."""
    payload = await _form_payload(request)
    payload.setdefault("is_active", 1)
    payload.setdefault("requires_api", 0)
    if payload.get("daily_limit"):
        payload["daily_limit"] = int(payload["daily_limit"])
    else:
        payload["daily_limit"] = None
    _services(request)["repository"].create_source_config(payload)
    return _redirect("/career/source-config")


@router.get("/career/news-radar", response_class=HTMLResponse)
def news_radar_page(request: Request):
    """Executa a rotina news radar page deste modulo."""
    repository = _services(request)["repository"]
    default_profile = repository.get_default_profile()
    return templates.TemplateResponse(
        request,
        "news_radar.html",
        {
            "request": request,
            "profiles": repository.list_professional_profiles(active_only=True),
            "news": repository.list_news_items(),
            "sources": repository.list_source_configs(active_only=True),
            "news_config": repository.get_app_setting(f"news_config:{default_profile['id']}") if default_profile else {},
        },
    )


@router.post("/career/news-radar/config")
async def save_news_config_form(request: Request):
    """salva dados de news config form."""
    payload = await _form_payload(request)
    profile_id = int(payload["profile_id"])
    _services(request)["repository"].save_app_setting(f"news_config:{profile_id}", payload)
    return _redirect("/career/news-radar")


@router.post("/career/news-radar")
async def create_news_form(request: Request):
    """cria um novo registro de news form."""
    payload = await _form_payload(request)
    profile_id = int(payload["profile_id"]) if payload.get("profile_id") else None
    news = _services(request)["repository"].create_news_item({**payload, "profile_id": profile_id})
    if profile_id:
        try:
            _career_service(request, "news_pipeline").classify_news(news["id"], profile_id)
        except ValueError as exc:
            _handle_value_error(exc)
    return _redirect("/career/news-radar")


@router.post("/career/news-radar/collect")
async def collect_news_form(request: Request):
    """coleta dados externos e normaliza o resultado para o sistema."""
    payload = await _form_payload(request)
    profile_id = int(payload.get("profile_id") or _services(request)["repository"].get_default_profile()["id"])
    _career_service(request, "news_pipeline").collect_from_configured_sources(profile_id)
    return _redirect("/career/news-radar")


@router.get("/career/content-strategy", response_class=HTMLResponse)
def content_strategy_page(request: Request):
    """Executa a rotina content strategy page deste modulo."""
    repository = _services(request)["repository"]
    default_profile = repository.get_default_profile()
    return templates.TemplateResponse(
        request,
        "content_strategy.html",
        {
            "request": request,
            "profiles": repository.list_professional_profiles(active_only=True),
            "content_strategy": repository.get_app_setting(f"content_strategy:{default_profile['id']}") if default_profile else {},
        },
    )


@router.post("/career/content-strategy/config")
async def save_content_strategy_form(request: Request):
    """salva dados de content strategy form."""
    payload = await _form_payload(request)
    profile_id = int(payload["profile_id"])
    _services(request)["repository"].save_app_setting(f"content_strategy:{profile_id}", payload)
    return _redirect("/career/content-strategy")


@router.post("/career/content-strategy/manual")
async def generate_manual_content_form(request: Request):
    """gera generate manual content form como rascunho ou resposta estruturada."""
    payload = await _form_payload(request)
    _career_service(request, "content_pipeline").generate_manual_draft(
        int(payload["profile_id"]),
        str(payload.get("topic") or ""),
        str(payload.get("context") or ""),
    )
    return _redirect("/career/content-drafts")


@router.post("/career/content-strategy/comment")
async def generate_comment_form(request: Request):
    """gera generate comment form como rascunho ou resposta estruturada."""
    payload = await _form_payload(request)
    _career_service(request, "content_pipeline").generate_comment_draft(
        int(payload["profile_id"]),
        str(payload.get("topic") or ""),
        str(payload.get("context") or ""),
    )
    return _redirect("/career/content-drafts")


@router.get("/career/content-drafts", response_class=HTMLResponse)
def content_drafts_page(request: Request, status_filter: str | None = Query(default=None, alias="status")):
    """Executa a rotina content drafts page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "content_drafts.html",
        {
            "request": request,
            "drafts": repository.list_content_drafts(status=status_filter),
            "status_filter": status_filter,
        },
    )


@router.post("/career/content-drafts/{draft_id}/edit")
async def edit_draft_form(request: Request, draft_id: int):
    """Executa a rotina edit draft form deste modulo."""
    payload = await _form_payload(request)
    try:
        _career_service(request, "approval_service").edit(draft_id, payload)
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/content-drafts")


@router.post("/career/drafts/{draft_id}/{action}")
async def draft_action_form(request: Request, draft_id: int, action: str):
    """Executa a rotina draft action form deste modulo."""
    payload = await _form_payload(request)
    service = _career_service(request, "approval_service")
    try:
        if action == "review":
            service.transition(draft_id, "REVIEW", actor="user")
        elif action == "approve":
            service.approve(draft_id)
        elif action == "reject":
            service.reject(draft_id, reason=str(payload.get("reason") or ""))
        elif action == "copy":
            service.copy(draft_id)
        elif action == "publish":
            service.publish(draft_id)
        elif action == "archive":
            service.archive(draft_id)
        else:
            raise ValueError("Acao invalida.")
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/content-drafts")


@router.get("/career/ai-job-analysis", response_class=HTMLResponse)
def ai_job_analysis_page(request: Request):
    """Executa a rotina ai job analysis page deste modulo."""
    repository = _services(request)["repository"]
    jobs, _ = repository.list_jobs(valid_only=True, page=1, page_size=50, sort="recent_desc")
    return templates.TemplateResponse(
        request,
        "ai_job_analysis.html",
        {
            "request": request,
            "profiles": repository.list_professional_profiles(active_only=True),
            "jobs": jobs,
            "analyses": repository.list_ai_job_analysis(),
        },
    )


@router.post("/career/ai-job-analysis/analyze")
async def analyze_job_form(request: Request):
    """analisa analyze job form e devolve uma recomendacao estruturada."""
    payload = await _form_payload(request)
    try:
        _career_service(request, "opportunity_pipeline").analyze_job(
            str(payload["job_id"]),
            int(payload["profile_id"]),
            int(payload["search_config_id"]) if payload.get("search_config_id") else None,
        )
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/ai-job-analysis")


@router.get("/career/networking-targets", response_class=HTMLResponse)
def networking_targets_page(request: Request):
    """Executa a rotina networking targets page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "networking_targets.html",
        {
            "request": request,
            "profiles": repository.list_professional_profiles(active_only=True),
            "targets": repository.list_recruiter_targets(),
        },
    )


@router.post("/career/networking-targets")
async def networking_target_form(request: Request):
    """Executa a rotina networking target form deste modulo."""
    payload = await _form_payload(request)
    try:
        _career_service(request, "recruiter_pipeline").suggest_target(
            int(payload["profile_id"]),
            target_type=str(payload.get("target_type") or "") or None,
            company=str(payload.get("company") or ""),
            role=str(payload.get("role") or ""),
            reason=str(payload.get("reason") or ""),
        )
        latest = _services(request)["repository"].list_recruiter_targets(profile_id=int(payload["profile_id"]))[0]
        _services(request)["repository"].update_recruiter_target(
            latest["id"],
            {
                "name": payload.get("name"),
                "segment": payload.get("segment"),
                "location": payload.get("location"),
                "profile_url": payload.get("profile_url"),
                "connection_message": payload.get("message_template") or latest.get("connection_message"),
                "status": payload.get("status") or latest["status"],
                "last_interaction_at": payload.get("last_interaction_at"),
                "next_action_at": payload.get("next_action_at"),
                "notes": payload.get("notes") or payload.get("connection_goal") or payload.get("keywords"),
            },
        )
    except ValueError as exc:
        _handle_value_error(exc)
    return _redirect("/career/networking-targets")


@router.get("/career/approval-center", response_class=HTMLResponse)
def approval_center_page(request: Request):
    """Executa a rotina approval center page deste modulo."""
    repository = _services(request)["repository"]
    return templates.TemplateResponse(
        request,
        "approval_center.html",
        {
            "request": request,
            "drafts": repository.list_content_drafts(),
            "publishing_logs": repository.list_publishing_logs(limit=20),
            "ai_logs": repository.list_ai_execution_logs(limit=20),
        },
    )


@router.get("/api/career/dashboard")
def api_career_dashboard(request: Request):
    """Endpoint de API que processa career dashboard."""
    return _services(request)["repository"].get_career_dashboard_summary()


@router.get("/api/career/profiles")
def api_list_profiles(request: Request):
    """Endpoint de API que processa list profiles."""
    return _services(request)["repository"].list_professional_profiles()


@router.post("/api/career/profiles")
def api_create_profile(request: Request, payload: CareerProfilePayload):
    """Endpoint de API que processa create profile."""
    try:
        return _career_service(request, "profile_service").create_profile(payload.model_dump())
    except ValueError as exc:
        _handle_value_error(exc)


@router.get("/api/career/job-search-configs")
def api_list_job_search_configs(request: Request, profile_id: int | None = None):
    """Endpoint de API que processa list job search configs."""
    return _services(request)["repository"].list_job_search_configs(profile_id=profile_id)


@router.post("/api/career/job-search-configs")
def api_create_job_search_config(request: Request, payload: JobSearchConfigPayload):
    """Endpoint de API que processa create job search config."""
    return _services(request)["repository"].create_job_search_config(payload.model_dump())


@router.get("/api/career/source-configs")
def api_list_source_configs(request: Request):
    """Endpoint de API que processa list source configs."""
    return _services(request)["repository"].list_source_configs()


@router.post("/api/career/source-configs")
def api_create_source_config(request: Request, payload: SourceConfigPayload):
    """Endpoint de API que processa create source config."""
    return _services(request)["repository"].create_source_config(payload.model_dump())


@router.post("/api/career/jobs/{job_hash}/analyze")
def api_analyze_job(request: Request, job_hash: str, payload: AnalyzeJobPayload):
    """Endpoint de API que processa analyze job."""
    try:
        return _career_service(request, "opportunity_pipeline").analyze_job(
            job_hash,
            payload.profile_id,
            payload.search_config_id,
        )
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/content/manual")
def api_generate_manual_content(request: Request, payload: ManualContentPayload):
    """Endpoint de API que processa generate manual content."""
    try:
        return _career_service(request, "content_pipeline").generate_manual_draft(
            payload.profile_id,
            payload.topic,
            payload.context or "",
        )
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/content/comment")
def api_generate_comment(request: Request, payload: ManualContentPayload):
    """Endpoint de API que processa generate comment."""
    try:
        return _career_service(request, "content_pipeline").generate_comment_draft(
            payload.profile_id,
            payload.topic,
            payload.context or "",
        )
    except ValueError as exc:
        _handle_value_error(exc)


@router.get("/api/career/drafts")
def api_list_drafts(request: Request, status_filter: str | None = Query(default=None, alias="status")):
    """Endpoint de API que processa list drafts."""
    return _services(request)["repository"].list_content_drafts(status=status_filter)


@router.patch("/api/career/drafts/{draft_id}")
def api_edit_draft(request: Request, draft_id: int, payload: DraftEditPayload):
    """Endpoint de API que processa edit draft."""
    try:
        return _career_service(request, "approval_service").edit(
            draft_id,
            {key: value for key, value in payload.model_dump().items() if value is not None},
        )
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/drafts/{draft_id}/approve")
def api_approve_draft(request: Request, draft_id: int):
    """Endpoint de API que processa approve draft."""
    try:
        return _career_service(request, "approval_service").approve(draft_id)
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/drafts/{draft_id}/reject")
def api_reject_draft(request: Request, draft_id: int, payload: RejectPayload | None = None):
    """Endpoint de API que processa reject draft."""
    try:
        return _career_service(request, "approval_service").reject(draft_id, reason=payload.reason if payload else "")
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/drafts/{draft_id}/copy")
def api_copy_draft(request: Request, draft_id: int):
    """Endpoint de API que processa copy draft."""
    try:
        return _career_service(request, "approval_service").copy(draft_id)
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/drafts/{draft_id}/publish")
def api_publish_draft(request: Request, draft_id: int):
    """Endpoint de API que processa publish draft."""
    try:
        return _career_service(request, "approval_service").publish(draft_id)
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/news")
def api_create_news(request: Request, payload: NewsPayload):
    """Endpoint de API que processa create news."""
    news = _services(request)["repository"].create_news_item(payload.model_dump())
    if payload.profile_id:
        try:
            return _career_service(request, "news_pipeline").classify_news(news["id"], payload.profile_id)
        except ValueError as exc:
            _handle_value_error(exc)
    return news


@router.post("/api/career/news/{news_id}/classify")
def api_classify_news(request: Request, news_id: int, payload: AnalyzeJobPayload):
    """Endpoint de API que processa classify news."""
    try:
        return _career_service(request, "news_pipeline").classify_news(news_id, payload.profile_id, payload.search_config_id)
    except ValueError as exc:
        _handle_value_error(exc)


@router.post("/api/career/networking/suggest")
def api_networking_suggest(request: Request, payload: RecruiterSuggestionPayload):
    """Endpoint de API que processa networking suggest."""
    try:
        return _career_service(request, "recruiter_pipeline").suggest_target(
            payload.profile_id,
            target_type=payload.target_type,
            company=payload.company or "",
            role=payload.role or "",
            reason=payload.reason or "",
        )
    except ValueError as exc:
        _handle_value_error(exc)


@router.get("/api/career/export/{entity}")
def api_export_career_entity(request: Request, entity: str, format: str = Query(default="json", pattern="^(json|csv|markdown|xlsx)$")):
    """Endpoint de API que processa export career entity."""
    records = _career_export_records(request, entity)
    filename = f"{entity}.{format}"
    if format == "json":
        return {"items": records, "total": len(records)}
    if format == "csv":
        return Response(
            _records_to_csv(records),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    if format == "markdown":
        return Response(
            _records_to_markdown(records),
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="{entity}.md"'},
        )
    buffer = _records_to_xlsx(records)
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{entity}.xlsx"'},
    )
