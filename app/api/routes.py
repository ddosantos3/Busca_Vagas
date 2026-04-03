from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")


class JobUpdatePayload(BaseModel):
    status: str | None = None
    notes: str | None = None


class SearchProfilePayload(BaseModel):
    keywords: list[str]


class RunPipelinePayload(BaseModel):
    query: str | None = None
    sources: list[str] | None = None
    keywords: list[str] | None = None
    persist_profile: bool = False


def _services(request: Request):
    return request.app.state.services


def _parse_query_terms(query: str | None) -> list[str]:
    if not query:
        return []
    return [term.strip() for term in re.split(r"[\r\n,;]+", query) if term.strip()]


def _normalize_sources(request: Request, source_names: list[str] | None) -> list[str]:
    config = _services(request)["config"]
    enabled_sources = {source.name for source in config.sources if source.enabled}
    if source_names is None:
        return [source.name for source in config.sources if source.enabled]
    cleaned = [str(item).strip() for item in source_names if str(item).strip()]
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Selecione ao menos uma fonte para a coleta.",
        )
    invalid_sources = sorted({item for item in cleaned if item not in enabled_sources})
    if invalid_sources:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Fonte invalida informada: {', '.join(invalid_sources)}.",
        )
    return cleaned


def _source_label_map(request: Request) -> dict[str, str]:
    config = _services(request)["config"]
    return {source.name: source.label for source in config.sources}


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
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
    pipeline = _services(request)["pipeline"]
    return {"status": "ok", "running": pipeline.is_running()}


@router.get("/api/summary")
def summary(request: Request):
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
    repository = _services(request)["repository"]
    updated = repository.update_job_state(job_hash, status=payload.status, notes=payload.notes)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vaga nao encontrada.")
    return updated.model_dump(mode="json")


@router.get("/api/runs")
def list_runs(request: Request):
    repository = _services(request)["repository"]
    return repository.list_runs()


@router.get("/api/runs/{run_id}/sources")
def list_source_runs(request: Request, run_id: str):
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
    services = _services(request)
    config = services["config"]
    repository = services["repository"]
    return {
        "keywords": repository.get_search_profile(config.search.all_keywords),
        "default_keywords": config.search.all_keywords,
    }


@router.put("/api/preferences/search-profile")
def save_search_profile(request: Request, payload: SearchProfilePayload):
    services = _services(request)
    repository = services["repository"]
    saved = repository.save_search_profile(payload.keywords)
    return {"keywords": saved}


@router.post("/api/pipeline/run")
def trigger_run(request: Request, payload: RunPipelinePayload | None = None):
    services = _services(request)
    pipeline = services["pipeline"]
    repository = services["repository"]
    if pipeline.is_running():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ja existe uma coleta em andamento.")
    manual_query = payload.query.strip() if payload and payload.query else ""
    keywords = _parse_query_terms(manual_query) if manual_query else (payload.keywords if payload else None)
    selected_sources = _normalize_sources(request, payload.sources if payload else None)
    if payload and payload.query is not None and not keywords:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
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
    pipeline = _services(request)["pipeline"]
    updated = pipeline.reprocess_existing(run_id=run_id)
    return {"updated": updated}


@router.get("/api/export/latest")
def latest_export(request: Request):
    repository = _services(request)["repository"]
    export_path = repository.latest_export_path()
    if not export_path or not Path(export_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhum export disponivel.")
    return FileResponse(export_path, filename=Path(export_path).name)
