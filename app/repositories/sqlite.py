from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from app.core.config import get_runtime_settings
from app.core.utils import to_utc_iso
from app.domain.models import DashboardSummary, JobRecord, PipelineRun, RunCounts, ScoreBreakdownItem


class SQLiteRepository:
    def __init__(self, db_path: str | None = None) -> None:
        settings = get_runtime_settings()
        self.db_path = db_path or str(Path(settings.data_dir) / "buscador.db")
        self._write_lock = threading.Lock()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode=WAL;

                CREATE TABLE IF NOT EXISTS jobs (
                    job_hash TEXT PRIMARY KEY,
                    source_name TEXT NOT NULL,
                    source_label TEXT NOT NULL,
                    source_category TEXT NOT NULL,
                    strategic_relevance TEXT NOT NULL,
                    company_type TEXT,
                    external_id TEXT,
                    company_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    normalized_title TEXT NOT NULL,
                    seniority TEXT,
                    employment_type TEXT,
                    work_model TEXT,
                    location_text TEXT,
                    remote_br INTEGER NOT NULL,
                    brazil_context INTEGER NOT NULL,
                    language_context TEXT,
                    published_at TEXT,
                    collected_at TEXT NOT NULL,
                    detail_url TEXT NOT NULL,
                    apply_url TEXT,
                    public_email TEXT,
                    company_domain TEXT,
                    contact_status TEXT NOT NULL,
                    contact_inference TEXT,
                    recruiter_reference TEXT,
                    score INTEGER NOT NULL,
                    score_summary TEXT,
                    score_breakdown_json TEXT NOT NULL,
                    keywords_matched_json TEXT NOT NULL,
                    filter_reasons_json TEXT NOT NULL,
                    description_summary TEXT,
                    description_text TEXT,
                    competition_signal TEXT,
                    is_valid INTEGER NOT NULL,
                    discard_reason TEXT,
                    status TEXT NOT NULL,
                    notes TEXT NOT NULL,
                    raw_metadata_json TEXT NOT NULL,
                    first_seen_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL,
                    last_run_id TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score DESC);
                CREATE INDEX IF NOT EXISTS idx_jobs_published ON jobs(published_at DESC);
                CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source_name);
                CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
                CREATE INDEX IF NOT EXISTS idx_jobs_valid ON jobs(is_valid);

                CREATE TABLE IF NOT EXISTS pipeline_runs (
                    run_id TEXT PRIMARY KEY,
                    trigger TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    status TEXT NOT NULL,
                    priority_window TEXT,
                    export_path TEXT,
                    error_message TEXT,
                    counts_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS source_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    collected_count INTEGER NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    error_message TEXT,
                    FOREIGN KEY(run_id) REFERENCES pipeline_runs(run_id)
                );

                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            connection.commit()

    def _serialize_job(self, job: JobRecord) -> dict[str, Any]:
        return {
            "job_hash": job.job_hash,
            "source_name": job.source_name,
            "source_label": job.source_label,
            "source_category": job.source_category,
            "strategic_relevance": job.strategic_relevance,
            "company_type": job.company_type,
            "external_id": job.external_id,
            "company_name": job.company_name,
            "title": job.title,
            "normalized_title": job.normalized_title,
            "seniority": job.seniority,
            "employment_type": job.employment_type,
            "work_model": job.work_model,
            "location_text": job.location_text,
            "remote_br": int(job.remote_br),
            "brazil_context": int(job.brazil_context),
            "language_context": job.language_context,
            "published_at": to_utc_iso(job.published_at),
            "collected_at": to_utc_iso(job.collected_at),
            "detail_url": job.detail_url,
            "apply_url": job.apply_url,
            "public_email": job.public_email,
            "company_domain": job.company_domain,
            "contact_status": job.contact_status.value,
            "contact_inference": job.contact_inference,
            "recruiter_reference": job.recruiter_reference,
            "score": job.score,
            "score_summary": job.score_summary,
            "score_breakdown_json": json.dumps([item.model_dump() for item in job.score_breakdown], ensure_ascii=False),
            "keywords_matched_json": json.dumps(job.keywords_matched, ensure_ascii=False),
            "filter_reasons_json": json.dumps(job.filter_reasons, ensure_ascii=False),
            "description_summary": job.description_summary,
            "description_text": job.description_text,
            "competition_signal": job.competition_signal,
            "is_valid": int(job.is_valid),
            "discard_reason": job.discard_reason,
            "status": job.status.value,
            "notes": job.notes,
            "raw_metadata_json": json.dumps(job.raw_metadata, ensure_ascii=False),
            "first_seen_at": to_utc_iso(job.first_seen_at),
            "last_seen_at": to_utc_iso(job.last_seen_at),
            "last_run_id": job.last_run_id,
        }

    def _deserialize_job(self, row: sqlite3.Row) -> JobRecord:
        return JobRecord.model_validate(
            {
                **dict(row),
                "remote_br": bool(row["remote_br"]),
                "brazil_context": bool(row["brazil_context"]),
                "is_valid": bool(row["is_valid"]),
                "score_breakdown": [ScoreBreakdownItem.model_validate(item) for item in json.loads(row["score_breakdown_json"] or "[]")],
                "keywords_matched": json.loads(row["keywords_matched_json"] or "[]"),
                "filter_reasons": json.loads(row["filter_reasons_json"] or "[]"),
                "raw_metadata": json.loads(row["raw_metadata_json"] or "{}"),
            }
        )

    def upsert_job(self, job: JobRecord) -> None:
        payload = self._serialize_job(job)
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO jobs (
                    job_hash, source_name, source_label, source_category, strategic_relevance,
                    company_type, external_id, company_name, title, normalized_title, seniority,
                    employment_type, work_model, location_text, remote_br, brazil_context,
                    language_context, published_at, collected_at, detail_url, apply_url,
                    public_email, company_domain, contact_status, contact_inference,
                    recruiter_reference, score, score_summary, score_breakdown_json,
                    keywords_matched_json, filter_reasons_json, description_summary,
                    description_text, competition_signal, is_valid, discard_reason,
                    status, notes, raw_metadata_json, first_seen_at, last_seen_at, last_run_id
                ) VALUES (
                    :job_hash, :source_name, :source_label, :source_category, :strategic_relevance,
                    :company_type, :external_id, :company_name, :title, :normalized_title, :seniority,
                    :employment_type, :work_model, :location_text, :remote_br, :brazil_context,
                    :language_context, :published_at, :collected_at, :detail_url, :apply_url,
                    :public_email, :company_domain, :contact_status, :contact_inference,
                    :recruiter_reference, :score, :score_summary, :score_breakdown_json,
                    :keywords_matched_json, :filter_reasons_json, :description_summary,
                    :description_text, :competition_signal, :is_valid, :discard_reason,
                    :status, :notes, :raw_metadata_json, :first_seen_at, :last_seen_at, :last_run_id
                )
                ON CONFLICT(job_hash) DO UPDATE SET
                    source_name = excluded.source_name,
                    source_label = excluded.source_label,
                    source_category = excluded.source_category,
                    strategic_relevance = excluded.strategic_relevance,
                    company_type = excluded.company_type,
                    external_id = excluded.external_id,
                    company_name = excluded.company_name,
                    title = excluded.title,
                    normalized_title = excluded.normalized_title,
                    seniority = excluded.seniority,
                    employment_type = excluded.employment_type,
                    work_model = excluded.work_model,
                    location_text = excluded.location_text,
                    remote_br = excluded.remote_br,
                    brazil_context = excluded.brazil_context,
                    language_context = excluded.language_context,
                    published_at = excluded.published_at,
                    collected_at = excluded.collected_at,
                    detail_url = excluded.detail_url,
                    apply_url = excluded.apply_url,
                    public_email = excluded.public_email,
                    company_domain = excluded.company_domain,
                    contact_status = excluded.contact_status,
                    contact_inference = excluded.contact_inference,
                    recruiter_reference = excluded.recruiter_reference,
                    score = excluded.score,
                    score_summary = excluded.score_summary,
                    score_breakdown_json = excluded.score_breakdown_json,
                    keywords_matched_json = excluded.keywords_matched_json,
                    filter_reasons_json = excluded.filter_reasons_json,
                    description_summary = excluded.description_summary,
                    description_text = excluded.description_text,
                    competition_signal = excluded.competition_signal,
                    is_valid = excluded.is_valid,
                    discard_reason = excluded.discard_reason,
                    raw_metadata_json = excluded.raw_metadata_json,
                    first_seen_at = jobs.first_seen_at,
                    last_seen_at = excluded.last_seen_at,
                    last_run_id = excluded.last_run_id,
                    updated_at = CURRENT_TIMESTAMP
                """,
                payload,
            )
            connection.commit()

    def get_job(self, job_hash: str) -> JobRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE job_hash = ?", (job_hash,)).fetchone()
        return self._deserialize_job(row) if row else None

    def list_jobs(
        self,
        *,
        run_id: str | None = None,
        search: str | None = None,
        source: str | None = None,
        min_score: int | None = None,
        since_hours: int | None = None,
        remote_br: bool | None = None,
        status: str | None = None,
        level: str | None = None,
        company: str | None = None,
        valid_only: bool | None = None,
        engine_state: str | None = None,
        page: int = 1,
        page_size: int = 25,
        sort: str = "score_desc",
    ) -> tuple[list[JobRecord], int]:
        conditions: list[str] = []
        params: list[Any] = []
        if run_id:
            conditions.append("last_run_id = ?")
            params.append(run_id)
        if search:
            conditions.append("(title LIKE ? OR company_name LIKE ? OR description_summary LIKE ?)")
            needle = f"%{search}%"
            params.extend([needle, needle, needle])
        if source:
            conditions.append("source_name = ?")
            params.append(source)
        if min_score is not None:
            conditions.append("score >= ?")
            params.append(min_score)
        if since_hours is not None:
            conditions.append("datetime(published_at) >= datetime('now', ?)")
            params.append(f"-{since_hours} hours")
        if remote_br is not None:
            conditions.append("remote_br = ?")
            params.append(int(remote_br))
        if status:
            conditions.append("status = ?")
            params.append(status)
        if level:
            conditions.append("LOWER(COALESCE(seniority, '')) LIKE ?")
            params.append(f"%{level.lower()}%")
        if company:
            conditions.append("company_name LIKE ?")
            params.append(f"%{company}%")
        if valid_only is not None:
            conditions.append("is_valid = ?")
            params.append(int(valid_only))
        if engine_state == "approved":
            conditions.append("is_valid = 1")
        elif engine_state == "excluded":
            conditions.append("is_valid = 0")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        sort_map = {
            "score_desc": "score DESC, datetime(published_at) DESC",
            "recent_desc": "datetime(published_at) DESC, score DESC",
            "company_asc": "company_name ASC, score DESC",
            "source_asc": "source_label ASC, datetime(published_at) DESC",
        }
        order_clause = sort_map.get(sort, sort_map["score_desc"])
        offset = (page - 1) * page_size

        with self._connect() as connection:
            total = connection.execute(f"SELECT COUNT(*) FROM jobs {where_clause}", params).fetchone()[0]
            rows = connection.execute(
                f"SELECT * FROM jobs {where_clause} ORDER BY {order_clause} LIMIT ? OFFSET ?",
                [*params, page_size, offset],
            ).fetchall()
        return [self._deserialize_job(row) for row in rows], total

    def update_job_state(self, job_hash: str, *, status: str | None = None, notes: str | None = None) -> JobRecord | None:
        updates: list[str] = []
        params: list[Any] = []
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if notes is not None:
            updates.append("notes = ?")
            params.append(notes)
        if not updates:
            return self.get_job(job_hash)
        params.extend([job_hash])
        with self._write_lock, self._connect() as connection:
            connection.execute(
                f"UPDATE jobs SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE job_hash = ?",
                params,
            )
            connection.commit()
        return self.get_job(job_hash)

    def start_run(self, run: PipelineRun) -> None:
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO pipeline_runs (
                    run_id, trigger, started_at, ended_at, status, priority_window,
                    export_path, error_message, counts_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run.run_id,
                    run.trigger,
                    to_utc_iso(run.started_at),
                    to_utc_iso(run.ended_at),
                    run.status.value,
                    run.priority_window,
                    run.export_path,
                    run.error_message,
                    run.counts.model_dump_json(),
                ),
            )
            connection.commit()

    def finish_run(self, run: PipelineRun) -> None:
        self.start_run(run)

    def record_source_run(
        self,
        *,
        run_id: str,
        source_name: str,
        status: str,
        collected_count: int,
        duration_ms: int,
        error_message: str | None = None,
    ) -> None:
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO source_runs (
                    run_id, source_name, status, collected_count, duration_ms, error_message
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (run_id, source_name, status, collected_count, duration_ms, error_message),
            )
            connection.commit()

    def list_runs(self, limit: int = 15) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        runs: list[dict[str, Any]] = []
        for row in rows:
            runs.append(
                {
                    **dict(row),
                    "counts": json.loads(row["counts_json"] or "{}"),
                }
            )
        return runs

    def list_source_runs(self, run_id: str) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT source_name, status, collected_count, duration_ms, error_message FROM source_runs WHERE run_id = ? ORDER BY id",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def latest_export_path(self) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT export_path FROM pipeline_runs WHERE export_path IS NOT NULL ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
        return row["export_path"] if row else None

    def get_search_profile(self, default_keywords: list[str]) -> list[str]:
        with self._connect() as connection:
            row = connection.execute("SELECT value_json FROM app_settings WHERE key = 'search_profile'").fetchone()
        if not row:
            return default_keywords
        payload = json.loads(row["value_json"] or "{}")
        keywords = [str(item).strip() for item in payload.get("keywords", []) if str(item).strip()]
        return keywords or default_keywords

    def save_search_profile(self, keywords: list[str]) -> list[str]:
        cleaned = [str(item).strip() for item in keywords if str(item).strip()]
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES ('search_profile', ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (json.dumps({"keywords": cleaned}, ensure_ascii=False),),
            )
            connection.commit()
        return cleaned

    def get_dashboard_search_controls(self, default_query: str, default_sources: list[str]) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute("SELECT value_json FROM app_settings WHERE key = 'dashboard_search_controls'").fetchone()
        if not row:
            return {"query": default_query, "sources": default_sources, "last_run_id": None}
        payload = json.loads(row["value_json"] or "{}")
        query = str(payload.get("query") or "").strip() or default_query
        sources = [str(item).strip() for item in payload.get("sources", []) if str(item).strip()]
        return {
            "query": query,
            "sources": sources or default_sources,
            "last_run_id": str(payload.get("last_run_id") or "").strip() or None,
        }

    def save_dashboard_search_controls(self, query: str, sources: list[str], last_run_id: str | None = None) -> dict[str, Any]:
        cleaned_query = str(query or "").strip()
        cleaned_sources = [str(item).strip() for item in sources if str(item).strip()]
        payload = {
            "query": cleaned_query,
            "sources": cleaned_sources,
            "last_run_id": str(last_run_id or "").strip() or None,
        }
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES ('dashboard_search_controls', ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (json.dumps(payload, ensure_ascii=False),),
            )
            connection.commit()
        return payload

    def get_dashboard_summary(self, top_limit: int = 10) -> DashboardSummary:
        with self._connect() as connection:
            totals = {
                "capturadas": connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
                "validas": connection.execute("SELECT COUNT(*) FROM jobs WHERE is_valid = 1").fetchone()[0],
                "descartadas": connection.execute("SELECT COUNT(*) FROM jobs WHERE is_valid = 0").fetchone()[0],
                "top_opportunities": connection.execute("SELECT COUNT(*) FROM jobs WHERE is_valid = 1 AND score >= 9").fetchone()[0],
            }
            by_source = [dict(row) for row in connection.execute(
                """
                SELECT source_label AS label, COUNT(*) AS total
                FROM jobs
                GROUP BY source_label
                ORDER BY total DESC
                """
            ).fetchall()]
            by_level = [dict(row) for row in connection.execute(
                """
                SELECT COALESCE(seniority, 'Nao informado') AS label, COUNT(*) AS total
                FROM jobs
                GROUP BY COALESCE(seniority, 'Nao informado')
                ORDER BY total DESC
                """
            ).fetchall()]
            by_window = [
                {"label": "24h", "total": connection.execute("SELECT COUNT(*) FROM jobs WHERE datetime(published_at) >= datetime('now', '-24 hours')").fetchone()[0]},
                {"label": "48h", "total": connection.execute("SELECT COUNT(*) FROM jobs WHERE datetime(published_at) >= datetime('now', '-48 hours')").fetchone()[0]},
                {"label": "7d", "total": connection.execute("SELECT COUNT(*) FROM jobs WHERE datetime(published_at) >= datetime('now', '-7 days')").fetchone()[0]},
            ]
            avg_score_by_source = [dict(row) for row in connection.execute(
                """
                SELECT source_label AS label, ROUND(AVG(score), 1) AS average_score
                FROM jobs
                GROUP BY source_label
                ORDER BY average_score DESC
                """
            ).fetchall()]
            discard_rates = [dict(row) for row in connection.execute(
                """
                SELECT source_label AS label,
                       SUM(CASE WHEN is_valid = 0 THEN 1 ELSE 0 END) AS discarded,
                       COUNT(*) AS total
                FROM jobs
                GROUP BY source_label
                ORDER BY total DESC
                """
            ).fetchall()]
            top_companies = [dict(row) for row in connection.execute(
                """
                SELECT company_name AS label, COUNT(*) AS total
                FROM jobs
                GROUP BY company_name
                ORDER BY total DESC, company_name ASC
                LIMIT 8
                """
            ).fetchall()]
            recent_heatmap = [dict(row) for row in connection.execute(
                """
                SELECT strftime('%w', datetime(collected_at)) AS weekday,
                       strftime('%H', datetime(collected_at)) AS hour,
                       COUNT(*) AS total
                FROM jobs
                WHERE datetime(collected_at) >= datetime('now', '-7 days')
                GROUP BY weekday, hour
                ORDER BY weekday, hour
                """
            ).fetchall()]
            timeline = [dict(row) for row in connection.execute(
                """
                SELECT strftime('%Y-%m-%d', datetime(collected_at)) AS bucket,
                       COUNT(*) AS total
                FROM jobs
                WHERE datetime(collected_at) >= datetime('now', '-14 days')
                GROUP BY bucket
                ORDER BY bucket
                """
            ).fetchall()]
            top_jobs = [dict(row) for row in connection.execute(
                """
                SELECT job_hash, title, company_name, source_label, score, published_at, status, remote_br
                FROM jobs
                WHERE is_valid = 1
                ORDER BY score DESC, datetime(published_at) DESC
                LIMIT ?
                """,
                (top_limit,),
            ).fetchall()]
        return DashboardSummary(
            totals=totals,
            by_source=by_source,
            by_level=by_level,
            by_window=by_window,
            avg_score_by_source=avg_score_by_source,
            discard_rates=discard_rates,
            top_companies=top_companies,
            recent_heatmap=recent_heatmap,
            timeline=timeline,
            top_jobs=top_jobs,
            latest_runs=self.list_runs(limit=8),
            latest_export_path=self.latest_export_path(),
        )

    def reprocess_candidates(self, run_id: str | None = None) -> list[JobRecord]:
        query = "SELECT * FROM jobs"
        params: Iterable[Any] = ()
        if run_id:
            query += " WHERE last_run_id = ?"
            params = (run_id,)
        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [self._deserialize_job(row) for row in rows]
