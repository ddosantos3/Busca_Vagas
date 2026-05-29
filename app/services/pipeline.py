"""Orquestra coleta, deduplicacao, persistencia e exportacao de vagas."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import uuid
from datetime import datetime
from pathlib import Path

from app.collectors.registry import build_collectors
from app.core.config import AppConfig, get_app_config
from app.core.http import ResilientHttpClient
from app.core.logging import get_logger
from app.core.utils import now_in_timezone
from app.domain.enums import RunStatus
from app.domain.models import JobRecord, PipelineRun, RunCounts
from app.repositories.sqlite import SQLiteRepository
from app.services.exporter import ExcelExporter
from app.services.filter_engine import FilterEngine
from app.services.score_engine import ScoreEngine


class PipelineService:
    """Servico de aplicacao responsavel por coordenar regras de PipelineService."""
    def __init__(self, repository: SQLiteRepository, app_config: AppConfig | None = None) -> None:
        """Funcao interna que apoia pipeline em init."""
        self.repository = repository
        self.app_config = app_config or get_app_config()
        self.http_client = ResilientHttpClient()
        self.collectors = build_collectors(self.app_config, self.http_client)
        self.collector_map = {collector.source_name: collector for collector in self.collectors}
        self.filter_engine = FilterEngine(self.app_config)
        self.score_engine = ScoreEngine(self.app_config)
        self.exporter = ExcelExporter()
        self.logger = get_logger("pipeline")
        self._run_lock = threading.Lock()
        self._active_run_id: str | None = None

    def _priority_window(self, now: datetime) -> str | None:
        """Funcao interna que apoia pipeline em priority window."""
        current = now.strftime("%H:%M")
        for window in self.app_config.scheduler.priority_windows:
            start, end = window.split("-", maxsplit=1)
            if start <= current <= end:
                return window
        return None

    def _run_log_path(self, run_id: str) -> Path:
        """Funcao interna que apoia pipeline em run log path."""
        from app.core.config import get_runtime_settings

        settings = get_runtime_settings()
        log_dir = Path(settings.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir / f"{run_id}.log"

    def _write_run_log(self, run_id: str, message: str) -> None:
        """Funcao interna que apoia pipeline em write run log."""
        timestamp = now_in_timezone(self.app_config.app.default_timezone).isoformat()
        with self._run_log_path(run_id).open("a", encoding="utf-8") as handle:
            handle.write(f"{timestamp} | {message}\n")

    def is_running(self) -> bool:
        """verifica se running."""
        return self._run_lock.locked()

    def _resolve_search_terms(self, search_terms: list[str] | None = None) -> list[str]:
        """Funcao interna que apoia pipeline em resolve search terms."""
        if search_terms:
            cleaned = [term.strip() for term in search_terms if term.strip()]
            if cleaned:
                return cleaned
        return self.repository.get_search_profile(self.app_config.search.all_keywords)

    def _resolve_source_names(self, source_names: list[str] | None = None) -> list[str]:
        """Funcao interna que apoia pipeline em resolve source names."""
        if source_names:
            cleaned = [name.strip() for name in source_names if name and name.strip()]
            if cleaned:
                return cleaned
        return [collector.source_name for collector in self.collectors]

    def run(
        self,
        trigger: str = "manual",
        *,
        run_id: str | None = None,
        search_terms: list[str] | None = None,
        source_names: list[str] | None = None,
        apply_analysis: bool = False,
    ) -> PipelineRun:
        """Executa a rotina run deste modulo."""
        # Lock evita duas coletas simultaneas gravando a mesma base SQLite.
        if not self._run_lock.acquire(blocking=False):
            raise RuntimeError("Ja existe uma coleta em andamento.")

        self._active_run_id = run_id or uuid.uuid4().hex[:12]
        started_at = now_in_timezone(self.app_config.app.default_timezone)
        active_search_terms = self._resolve_search_terms(search_terms)
        active_source_names = self._resolve_source_names(source_names)
        run = PipelineRun(
            run_id=self._active_run_id,
            trigger=trigger,
            started_at=started_at,
            priority_window=self._priority_window(started_at),
            counts=RunCounts(),
        )
        self.repository.start_run(run)
        self._write_run_log(run.run_id, f"Execucao iniciada por {trigger}.")
        self._write_run_log(run.run_id, f"Termos ativos: {', '.join(active_search_terms)}")
        self._write_run_log(run.run_id, f"Fontes ativas: {', '.join(active_source_names)}")

        status = RunStatus.SUCCESS
        all_jobs: list[JobRecord] = []
        seen_hashes: set[str] = set()
        selected_collectors = [collector for collector in self.collectors if collector.source_name in active_source_names]
        source_result_map: dict[str, dict] = {}

        try:
            # Cada coletor recebe os termos ativos antes de chamar a fonte externa.
            for collector in selected_collectors:
                collector.set_search_terms(active_search_terms)

            # Coletores rodam em paralelo para reduzir o tempo percebido pelo usuario.
            with ThreadPoolExecutor(max_workers=max(1, min(4, len(selected_collectors)))) as executor:
                future_map = {executor.submit(collector.collect): collector for collector in selected_collectors}
                ordered_results = []
                for future in as_completed(future_map):
                    ordered_results.append(future.result())

            for collector in selected_collectors:
                result = next(item for item in ordered_results if item.source_name == collector.source_name)
                self.repository.record_source_run(
                    run_id=run.run_id,
                    source_name=result.source_name,
                    status=result.status.value,
                    collected_count=result.collected_count,
                    duration_ms=result.duration_ms,
                    error_message=result.error_message,
                )
                run.counts.collected += result.collected_count
                source_result_map[result.source_name] = {
                    "source_name": result.source_name,
                    "source_label": collector.source_config.label,
                    "status": result.status.value,
                    "collected_count": result.collected_count,
                    "returned_count": 0,
                    "duration_ms": result.duration_ms,
                    "error_message": result.error_message,
                }
                if result.error_message:
                    self._write_run_log(run.run_id, f"{result.source_name}: {result.error_message}")
                if result.status == RunStatus.PARTIAL:
                    status = RunStatus.PARTIAL
                if result.status == RunStatus.FAILED:
                    status = RunStatus.PARTIAL if all_jobs else RunStatus.FAILED

                for job in result.jobs:
                    # Deduplicacao da rodada evita contar/gravar a mesma vaga duas vezes.
                    if job.job_hash in seen_hashes:
                        run.counts.duplicate_hits += 1
                        continue
                    seen_hashes.add(job.job_hash)
                    collector_impl = self.collector_map.get(job.source_name)
                    if apply_analysis and collector_impl and collector_impl.source_config.supports_detail:
                        try:
                            # Enriquecimento detalhado e opcional para nao depender de todas as fontes.
                            job = collector_impl.enrich(job)
                        except Exception as exc:  # noqa: BLE001
                            self._write_run_log(run.run_id, f"Erro ao enriquecer {job.job_hash}: {exc}")
                    job.last_run_id = run.run_id
                    job.keywords_matched = list(active_search_terms)
                    if apply_analysis:
                        job = self.filter_engine.apply(job)
                    else:
                        job.is_valid = True
                        job.score = 0
                        job.score_summary = ""
                        job.score_breakdown = []
                        job.filter_reasons = []
                        job.discard_reason = None
                    all_jobs.append(job)
                    source_result_map[result.source_name]["returned_count"] += 1

            run.counts.unique_jobs = len(all_jobs)

            matched_jobs: list[JobRecord] = []
            for job in all_jobs:
                # O fluxo manual atual preserva resultados; filtros/score legados ficam opcionais.
                if apply_analysis and job.is_valid:
                    job = self.score_engine.score(job)
                elif not apply_analysis:
                    job.score = 0
                if job.is_valid:
                    matched_jobs.append(job)
                    run.counts.valid_jobs += 1
                else:
                    run.counts.discarded_jobs += 1
                self.repository.upsert_job(job)

            exported_jobs = sorted(matched_jobs, key=lambda item: (item.published_at or item.collected_at), reverse=True)
            run.counts.exported_jobs = len(exported_jobs)
            # Toda rodada gera Excel para uso externo e auditoria simples.
            run.export_path = self.exporter.export(run, exported_jobs)
            self._write_run_log(run.run_id, f"Excel salvo em {run.export_path}")
        except Exception as exc:  # noqa: BLE001
            status = RunStatus.FAILED
            run.error_message = str(exc)
            self._write_run_log(run.run_id, f"Falha fatal: {exc}")
            raise
        finally:
            run.status = status
            run.ended_at = now_in_timezone(self.app_config.app.default_timezone)
            self.repository.finish_run(run)
            self._write_run_log(run.run_id, f"Execucao concluida com status {run.status.value}.")
            self._active_run_id = None
            self._run_lock.release()

        run.source_results = [source_result_map[name] for name in active_source_names if name in source_result_map]
        return run

    def run_async(
        self,
        trigger: str = "manual",
        *,
        run_id: str | None = None,
        search_terms: list[str] | None = None,
        source_names: list[str] | None = None,
        apply_analysis: bool = False,
    ) -> str:
        """Executa a rotina run async deste modulo."""
        planned_run_id = run_id or uuid.uuid4().hex[:12]

        def target() -> None:
            """Executa a coleta em thread separada sem bloquear a requisicao HTTP."""
            try:
                self.run(
                    trigger=trigger,
                    run_id=planned_run_id,
                    search_terms=search_terms,
                    source_names=source_names,
                    apply_analysis=apply_analysis,
                )
            except Exception as exc:  # noqa: BLE001
                self.logger.exception("Falha na execucao assíncrona", extra={"context": str(exc)})

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return planned_run_id

    def reprocess_existing(self, run_id: str | None = None) -> int:
        """Executa a rotina reprocess existing deste modulo."""
        jobs = self.repository.reprocess_candidates(run_id)
        updated = 0
        for job in jobs:
            job = self.filter_engine.apply(job)
            if job.is_valid:
                job = self.score_engine.score(job)
            self.repository.upsert_job(job)
            updated += 1
        return updated
