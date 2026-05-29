"""Inicializa a aplicacao FastAPI, registra servicos globais e monta arquivos estaticos."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import ensure_runtime_directories, get_app_config
from app.core.logging import configure_logging
from app.repositories.sqlite import SQLiteRepository
from app.services.analytics import AnalyticsService
from app.services.approval_service import ApprovalService
from app.services.content_pipeline import ContentPipeline
from app.services.news_pipeline import NewsPipeline
from app.services.opportunity_pipeline import OpportunityPipeline
from app.services.pipeline import PipelineService
from app.services.profile_service import ProfileService
from app.services.recruiter_pipeline import RecruiterPipeline
from app.services.scheduler import SchedulerService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Executa a rotina lifespan deste modulo."""
    ensure_runtime_directories()
    configure_logging()
    config = get_app_config()
    repository = SQLiteRepository()
    pipeline = PipelineService(repository, config)
    analytics = AnalyticsService(repository)
    scheduler = SchedulerService(pipeline)
    profile_service = ProfileService(repository)
    opportunity_pipeline = OpportunityPipeline(repository)
    content_pipeline = ContentPipeline(repository)
    news_pipeline = NewsPipeline(repository)
    approval_service = ApprovalService(repository)
    recruiter_pipeline = RecruiterPipeline(repository)
    app.state.services = {
        "config": config,
        "repository": repository,
        "pipeline": pipeline,
        "analytics": analytics,
        "scheduler": scheduler,
        "profile_service": profile_service,
        "opportunity_pipeline": opportunity_pipeline,
        "content_pipeline": content_pipeline,
        "news_pipeline": news_pipeline,
        "approval_service": approval_service,
        "recruiter_pipeline": recruiter_pipeline,
    }
    scheduler.start()
    yield
    scheduler.shutdown()
    pipeline.http_client.close()


app = FastAPI(title="Career Growth Copilot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
app.include_router(router)
