from __future__ import annotations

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
    keywords: list[str] | None = None
    persist_profile: bool = False


def _services(request: Request):
    return request.app.state.services


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    services = _services(request)
    config = services["config"]
    repository = services["repository"]
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "request": request,
            "project_name": config.app.project_name,
            "sources": [source.model_dump() for source in config.sources],
            "keywords": config.search.all_keywords,
            "saved_keywords": repository.get_search_profile(config.search.all_keywords),
            "priority_windows": config.scheduler.priority_windows,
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
    sort: str = Query(default="score_desc"),
):
    repository = _services(request)["repository"]
    jobs, total = repository.list_jobs(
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
    repository = _services(request)["repository"]
    job = repository.get_job(job_hash)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vaga nao encontrada.")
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
    return repository.list_source_runs(run_id)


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


@router.post("/api/pipeline/run", status_code=status.HTTP_202_ACCEPTED)
def trigger_run(request: Request, payload: RunPipelinePayload | None = None):
    pipeline = _services(request)["pipeline"]
    repository = _services(request)["repository"]
    if pipeline.is_running():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ja existe uma coleta em andamento.")
    keywords = payload.keywords if payload else None
    if payload and payload.persist_profile and keywords is not None:
        repository.save_search_profile(keywords)
    run_id = pipeline.run_async(trigger="manual", search_terms=keywords)
    return {"run_id": run_id, "status": "scheduled"}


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
