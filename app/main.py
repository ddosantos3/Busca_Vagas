from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.core.config import ensure_runtime_directories, get_app_config
from app.core.logging import configure_logging
from app.repositories.sqlite import SQLiteRepository
from app.services.analytics import AnalyticsService
from app.services.pipeline import PipelineService
from app.services.scheduler import SchedulerService


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_runtime_directories()
    configure_logging()
    config = get_app_config()
    repository = SQLiteRepository()
    pipeline = PipelineService(repository, config)
    analytics = AnalyticsService(repository)
    scheduler = SchedulerService(pipeline)
    scheduler.start()
    app.state.services = {
        "config": config,
        "repository": repository,
        "pipeline": pipeline,
        "analytics": analytics,
        "scheduler": scheduler,
    }
    yield
    scheduler.shutdown()
    pipeline.http_client.close()


app = FastAPI(title="Buscador de Vagas Remotas", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
app.include_router(router)

