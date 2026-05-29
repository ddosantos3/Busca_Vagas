"""Registra rotinas agendadas seguras com APScheduler."""

from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import get_runtime_settings
from app.core.logging import get_logger
from app.services.pipeline import PipelineService


class SchedulerService:
    """Servico de aplicacao responsavel por coordenar regras de SchedulerService."""
    def __init__(self, pipeline_service: PipelineService) -> None:
        """Funcao interna que apoia scheduler em init."""
        self.pipeline_service = pipeline_service
        self.settings = get_runtime_settings()
        self.logger = get_logger("scheduler")
        self.scheduler = BackgroundScheduler(timezone=self.settings.timezone)
        self._configured = False

    def start(self) -> None:
        """Executa a rotina start deste modulo."""
        if not self.settings.scheduler_enabled or self._configured:
            return
        trigger = CronTrigger.from_crontab(self.settings.scheduler_cron or "0 */2 * * *", timezone=self.settings.timezone)
        self.scheduler.add_job(self._run_job, trigger=trigger, id="job_search_daily", replace_existing=True, max_instances=1)
        self.scheduler.add_job(self._run_news_radar, trigger=trigger, id="news_radar_daily", replace_existing=True, max_instances=1)
        self.scheduler.add_job(self._weekly_content_plan, trigger="cron", day_of_week="mon", hour=8, id="weekly_content_plan", replace_existing=True)
        self.scheduler.add_job(
            self._weekly_opportunity_report,
            trigger="cron",
            day_of_week="fri",
            hour=17,
            id="weekly_opportunity_report",
            replace_existing=True,
        )
        self.scheduler.add_job(self._cleanup_old_drafts, trigger="cron", hour=3, id="cleanup_old_drafts", replace_existing=True)
        self.scheduler.start()
        self._configured = True
        self.logger.info("Scheduler iniciado", extra={"context": self.settings.scheduler_cron or "0 */2 * * *"})

    def shutdown(self) -> None:
        """Executa a rotina shutdown deste modulo."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def _run_job(self) -> None:
        """Funcao interna que apoia scheduler em run job."""
        try:
            self.pipeline_service.run(trigger="scheduler")
        except RuntimeError as exc:
            self.logger.warning("Execucao ignorada", extra={"context": str(exc)})

    def _run_news_radar(self) -> None:
        """Funcao interna que apoia scheduler em run news radar."""
        self.logger.info("Rotina news_radar_daily registrada em modo seguro", extra={"context": "sem publicacao automatica"})

    def _weekly_content_plan(self) -> None:
        """Funcao interna que apoia scheduler em weekly content plan."""
        self.logger.info("Rotina weekly_content_plan registrada em modo seguro", extra={"context": "rascunhos exigem aprovacao"})

    def _weekly_opportunity_report(self) -> None:
        """Funcao interna que apoia scheduler em weekly opportunity report."""
        self.logger.info("Rotina weekly_opportunity_report registrada em modo seguro", extra={"context": "relatorio futuro"})

    def _cleanup_old_drafts(self) -> None:
        """Funcao interna que apoia scheduler em cleanup old drafts."""
        self.logger.info("Rotina cleanup_old_drafts registrada", extra={"context": "sem exclusao automatica nesta fase"})
