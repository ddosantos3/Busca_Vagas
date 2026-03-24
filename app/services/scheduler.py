from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import get_runtime_settings
from app.core.logging import get_logger
from app.services.pipeline import PipelineService


class SchedulerService:
    def __init__(self, pipeline_service: PipelineService) -> None:
        self.pipeline_service = pipeline_service
        self.settings = get_runtime_settings()
        self.logger = get_logger("scheduler")
        self.scheduler = BackgroundScheduler(timezone=self.settings.timezone)
        self._configured = False

    def start(self) -> None:
        if not self.settings.scheduler_enabled or self._configured:
            return
        trigger = CronTrigger.from_crontab(self.settings.scheduler_cron or "0 */2 * * *", timezone=self.settings.timezone)
        self.scheduler.add_job(self._run_job, trigger=trigger, id="pipeline", replace_existing=True, max_instances=1)
        self.scheduler.start()
        self._configured = True
        self.logger.info("Scheduler iniciado", extra={"context": self.settings.scheduler_cron or "0 */2 * * *"})

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def _run_job(self) -> None:
        try:
            self.pipeline_service.run(trigger="scheduler")
        except RuntimeError as exc:
            self.logger.warning("Execucao ignorada", extra={"context": str(exc)})
