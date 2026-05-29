"""Centraliza o schema SQLite e todas as operacoes de persistencia local."""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.config import get_runtime_settings
from app.core.utils import to_utc_iso
from app.domain.models import DashboardSummary, JobRecord, PipelineRun, RunCounts, ScoreBreakdownItem


class SQLiteRepository:
    """Representa SQLiteRepository dentro da arquitetura do projeto."""
    def __init__(self, db_path: str | None = None) -> None:
        """Funcao interna que apoia sqlite em init."""
        settings = get_runtime_settings()
        self.db_path = db_path or self._resolve_db_path(settings.database_url, settings.data_dir)
        self._write_lock = threading.Lock()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def _resolve_db_path(self, database_url: str, data_dir: str) -> str:
        """Funcao interna que apoia sqlite em resolve db path."""
        if database_url.startswith("sqlite:///"):
            raw_path = database_url.replace("sqlite:///", "", 1)
            return str(Path(raw_path))
        return str(Path(data_dir) / "buscador.db")

    def _now_iso(self) -> str:
        """Funcao interna que apoia sqlite em now iso."""
        return datetime.now(UTC).isoformat()

    def _connect(self) -> sqlite3.Connection:
        """Funcao interna que apoia sqlite em connect."""
        connection = sqlite3.connect(self.db_path, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        """Executa a rotina initialize deste modulo."""
        with self._connect() as connection:
            # O schema e idempotente: pode rodar varias vezes sem apagar dados existentes.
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

                CREATE TABLE IF NOT EXISTS professional_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    area TEXT,
                    current_role TEXT,
                    desired_roles TEXT,
                    professional_summary TEXT,
                    primary_skills TEXT,
                    secondary_skills TEXT,
                    technologies TEXT,
                    relevant_experiences TEXT,
                    important_projects TEXT,
                    seniority_level TEXT,
                    location TEXT,
                    work_model TEXT,
                    salary_expectation TEXT,
                    languages TEXT,
                    target_segments TEXT,
                    blocked_segments TEXT,
                    communication_tone TEXT,
                    positive_keywords TEXT,
                    negative_keywords TEXT,
                    default_hashtags TEXT,
                    career_goal TEXT,
                    is_active INTEGER DEFAULT 1,
                    is_default INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS job_search_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    keywords TEXT,
                    desired_roles TEXT,
                    location TEXT,
                    work_model TEXT,
                    seniority TEXT,
                    contract_type TEXT,
                    salary_range TEXT,
                    sources TEXT,
                    target_companies TEXT,
                    blocked_companies TEXT,
                    required_technologies TEXT,
                    desired_technologies TEXT,
                    required_words TEXT,
                    excluded_words TEXT,
                    max_results INTEGER DEFAULT 50,
                    search_period_days INTEGER DEFAULT 7,
                    frequency TEXT,
                    min_score_to_show INTEGER DEFAULT 50,
                    min_score_for_ai INTEGER DEFAULT 70,
                    is_active INTEGER DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT,
                    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
                );

                CREATE TABLE IF NOT EXISTS source_configs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    url TEXT,
                    niche TEXT,
                    country TEXT,
                    language TEXT,
                    frequency TEXT,
                    selector_rule TEXT,
                    requires_api INTEGER DEFAULT 0,
                    api_key_env TEXT,
                    daily_limit INTEGER,
                    is_active INTEGER DEFAULT 1,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS news_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER,
                    title TEXT NOT NULL,
                    source TEXT,
                    url TEXT,
                    published_at TEXT,
                    collected_at TEXT NOT NULL,
                    summary TEXT,
                    raw_content TEXT,
                    relevance_score INTEGER,
                    risk_level TEXT,
                    market_impact TEXT,
                    profile_connection TEXT,
                    recommendation TEXT,
                    status TEXT DEFAULT 'NEW',
                    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
                );

                CREATE TABLE IF NOT EXISTS ai_job_analysis (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id TEXT NOT NULL,
                    profile_id INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    fit_level TEXT,
                    reason TEXT,
                    strengths TEXT,
                    gaps TEXT,
                    found_keywords TEXT,
                    missing_keywords TEXT,
                    recommended_action TEXT,
                    recruiter_message TEXT,
                    user_summary TEXT,
                    generates_linkedin_content INTEGER DEFAULT 0,
                    post_idea TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
                );

                CREATE TABLE IF NOT EXISTS content_drafts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER,
                    source_type TEXT NOT NULL,
                    source_id TEXT,
                    platform TEXT DEFAULT 'linkedin',
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    short_version TEXT,
                    technical_version TEXT,
                    hashtags TEXT,
                    cta TEXT,
                    suggested_image TEXT,
                    fixed_comment TEXT,
                    risk_level TEXT DEFAULT 'LOW',
                    status TEXT NOT NULL DEFAULT 'DRAFT',
                    origin TEXT,
                    prompt_name TEXT,
                    prompt_version TEXT,
                    created_by TEXT,
                    approved_by TEXT,
                    copied_by TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT,
                    approved_at TEXT,
                    published_at TEXT,
                    copied_at TEXT,
                    rejection_reason TEXT,
                    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
                );

                CREATE TABLE IF NOT EXISTS recruiter_targets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id INTEGER,
                    name TEXT,
                    target_type TEXT,
                    role TEXT,
                    company TEXT,
                    segment TEXT,
                    location TEXT,
                    profile_url TEXT,
                    reason TEXT,
                    priority TEXT,
                    connection_message TEXT,
                    followup_message TEXT,
                    comment_suggestion TEXT,
                    status TEXT DEFAULT 'A_MAPEAR',
                    last_interaction_at TEXT,
                    next_action_at TEXT,
                    notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT,
                    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
                );

                CREATE TABLE IF NOT EXISTS publishing_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content_draft_id INTEGER NOT NULL,
                    platform TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    request_payload TEXT,
                    response_payload TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(content_draft_id) REFERENCES content_drafts(id)
                );

                CREATE TABLE IF NOT EXISTS ai_execution_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name TEXT NOT NULL,
                    profile_id INTEGER,
                    input_reference TEXT,
                    prompt_name TEXT,
                    model TEXT,
                    tokens_input INTEGER,
                    tokens_output INTEGER,
                    estimated_cost TEXT,
                    status TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
            connection.commit()
        # Cria o perfil inicial apenas quando o banco ainda nao tem perfis cadastrados.
        self.seed_initial_profile()

    def _row_to_dict(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        """Funcao interna que apoia sqlite em row to dict."""
        return dict(row) if row else None

    def _rows_to_dicts(self, rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
        """Funcao interna que apoia sqlite em rows to dicts."""
        return [dict(row) for row in rows]

    def _insert_record(self, table: str, allowed_fields: list[str], payload: dict[str, Any]) -> dict[str, Any]:
        """Funcao interna que apoia sqlite em insert record."""
        now = self._now_iso()
        # Allowlist protege contra campos inesperados vindos de formularios ou APIs.
        data = {field: payload.get(field) for field in allowed_fields if field in payload}
        if "created_at" in allowed_fields:
            data.setdefault("created_at", now)
        if "updated_at" in allowed_fields:
            data.setdefault("updated_at", None)
        fields = list(data.keys())
        placeholders = [f":{field}" for field in fields]
        with self._write_lock, self._connect() as connection:
            cursor = connection.execute(
                f"INSERT INTO {table} ({', '.join(fields)}) VALUES ({', '.join(placeholders)})",
                data,
            )
            connection.commit()
            row = connection.execute(f"SELECT * FROM {table} WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)

    def _update_record(self, table: str, record_id: int, allowed_fields: list[str], payload: dict[str, Any]) -> dict[str, Any] | None:
        """Funcao interna que apoia sqlite em update record."""
        # Atualiza somente colunas conhecidas da tabela para evitar SQL dinamico inseguro.
        data = {field: payload.get(field) for field in allowed_fields if field in payload}
        if "updated_at" in allowed_fields:
            data["updated_at"] = self._now_iso()
        if not data:
            return self.get_record_by_id(table, record_id)
        assignments = [f"{field} = :{field}" for field in data]
        data["id"] = record_id
        with self._write_lock, self._connect() as connection:
            connection.execute(f"UPDATE {table} SET {', '.join(assignments)} WHERE id = :id", data)
            connection.commit()
            row = connection.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
        return dict(row) if row else None

    def get_record_by_id(self, table: str, record_id: int) -> dict[str, Any] | None:
        """busca e retorna record by id."""
        with self._connect() as connection:
            row = connection.execute(f"SELECT * FROM {table} WHERE id = ?", (record_id,)).fetchone()
        return self._row_to_dict(row)

    @property
    def profile_fields(self) -> list[str]:
        """Executa a rotina profile fields deste modulo."""
        return [
            "name",
            "area",
            "current_role",
            "desired_roles",
            "professional_summary",
            "primary_skills",
            "secondary_skills",
            "technologies",
            "relevant_experiences",
            "important_projects",
            "seniority_level",
            "location",
            "work_model",
            "salary_expectation",
            "languages",
            "target_segments",
            "blocked_segments",
            "communication_tone",
            "positive_keywords",
            "negative_keywords",
            "default_hashtags",
            "career_goal",
            "is_active",
            "is_default",
            "created_at",
            "updated_at",
        ]

    def seed_initial_profile(self) -> None:
        """Executa a rotina seed initial profile deste modulo."""
        with self._connect() as connection:
            existing = connection.execute("SELECT COUNT(*) FROM professional_profiles").fetchone()[0]
        if existing:
            return
        # Perfil Douglas serve como exemplo inicial e nao impede cadastro de outros nichos.
        self.create_professional_profile(
            {
                "name": "Douglas - Tech/IA/SQL",
                "area": "Tecnologia",
                "current_role": "Suporte Tecnico Senior",
                "desired_roles": "\n".join(
                    [
                        "Analista de Sistemas",
                        "Desenvolvedor Backend",
                        "Desenvolvedor Python",
                        "Analista SQL",
                        "Technical Support Engineer",
                        "Solutions Engineer",
                        "AI Automation Specialist",
                        "Chatbot Developer",
                        "RAG Developer",
                        "Analista de Dados Junior/Pleno",
                    ]
                ),
                "professional_summary": (
                    "Profissional de Suporte Tecnico Senior com forte experiencia em SQL Server, analise tecnica de "
                    "sistemas ERP/SaaS, processos fiscais, integracoes, automacao e investigacao de problemas em "
                    "ambiente produtivo. Em evolucao estrategica para Backend, Python, IA aplicada, RAG, chatbots e "
                    "automacao de processos."
                ),
                "primary_skills": "\n".join(
                    [
                        "SQL Server",
                        "T-SQL",
                        "Python",
                        "FastAPI",
                        "APIs",
                        "ERP",
                        "SaaS",
                        "Suporte Tecnico Avancado",
                        "Automacao de Processos",
                        "IA Generativa",
                        "RAG",
                        "Chatbots",
                        "LangChain",
                        "LangSmith",
                        "Analise de incidentes",
                        "Integracoes fiscais",
                        "NF-e",
                        "NFS-e",
                    ]
                ),
                "technologies": "SQL Server, T-SQL, Python, FastAPI, APIs, LangChain, LangSmith, RAG, Chatbots",
                "communication_tone": (
                    "Profissional, direto, tecnico e humano. Evitar tom de guru, promessas exageradas e frases "
                    "genericas como apaixonado por tecnologia."
                ),
                "default_hashtags": (
                    "#InteligenciaArtificial #Python #SQL #Automacao #DesenvolvimentoDeSoftware #RAG #Chatbots #SaaS #ERP"
                ),
                "positive_keywords": "SQL, Python, FastAPI, API, ERP, SaaS, suporte tecnico, RAG, chatbot, automacao, backend",
                "negative_keywords": "call center, atendimento receptivo, porta a porta, vendas externas",
                "target_segments": "SaaS, ERP, tecnologia, dados, IA, automacao, software",
                "blocked_segments": "",
                "career_goal": "Migrar estrategicamente para backend, dados, automacao e IA aplicada sem perder a base operacional.",
                "seniority_level": "Senior/Pleno",
                "location": "Brasil",
                "work_model": "Remoto ou hibrido",
                "languages": "Portugues, Ingles tecnico",
                "is_active": 1,
                "is_default": 1,
            }
        )

    def list_professional_profiles(self, active_only: bool = False) -> list[dict[str, Any]]:
        """lista registros de professional profiles."""
        where = "WHERE is_active = 1" if active_only else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM professional_profiles {where} ORDER BY is_default DESC, name ASC"
            ).fetchall()
        return self._rows_to_dicts(rows)

    def get_professional_profile(self, profile_id: int) -> dict[str, Any] | None:
        """busca e retorna professional profile."""
        return self.get_record_by_id("professional_profiles", profile_id)

    def get_default_profile(self) -> dict[str, Any] | None:
        """busca e retorna default profile."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM professional_profiles WHERE is_default = 1 ORDER BY id LIMIT 1"
            ).fetchone()
            if not row:
                row = connection.execute(
                    "SELECT * FROM professional_profiles WHERE is_active = 1 ORDER BY id LIMIT 1"
                ).fetchone()
        return self._row_to_dict(row)

    def create_professional_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de professional profile."""
        data = {**payload}
        if data.get("is_default"):
            with self._write_lock, self._connect() as connection:
                connection.execute("UPDATE professional_profiles SET is_default = 0")
                connection.commit()
        return self._insert_record("professional_profiles", self.profile_fields, data)

    def update_professional_profile(self, profile_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de professional profile."""
        data = {**payload}
        if data.get("is_default"):
            with self._write_lock, self._connect() as connection:
                connection.execute("UPDATE professional_profiles SET is_default = 0 WHERE id <> ?", (profile_id,))
                connection.commit()
        return self._update_record("professional_profiles", profile_id, self.profile_fields, data)

    def set_default_profile(self, profile_id: int) -> dict[str, Any] | None:
        """define default profile."""
        with self._write_lock, self._connect() as connection:
            connection.execute("UPDATE professional_profiles SET is_default = 0")
            connection.execute(
                "UPDATE professional_profiles SET is_default = 1, is_active = 1, updated_at = ? WHERE id = ?",
                (self._now_iso(), profile_id),
            )
            connection.commit()
        return self.get_professional_profile(profile_id)

    @property
    def job_search_config_fields(self) -> list[str]:
        """Executa a rotina job search config fields deste modulo."""
        return [
            "profile_id",
            "name",
            "keywords",
            "desired_roles",
            "location",
            "work_model",
            "seniority",
            "contract_type",
            "salary_range",
            "sources",
            "target_companies",
            "blocked_companies",
            "required_technologies",
            "desired_technologies",
            "required_words",
            "excluded_words",
            "max_results",
            "search_period_days",
            "frequency",
            "min_score_to_show",
            "min_score_for_ai",
            "is_active",
            "created_at",
            "updated_at",
        ]

    def create_job_search_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de job search config."""
        return self._insert_record("job_search_configs", self.job_search_config_fields, payload)

    def update_job_search_config(self, config_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de job search config."""
        return self._update_record("job_search_configs", config_id, self.job_search_config_fields, payload)

    def list_job_search_configs(self, profile_id: int | None = None, active_only: bool = False) -> list[dict[str, Any]]:
        """lista registros de job search configs."""
        conditions: list[str] = []
        params: list[Any] = []
        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)
        if active_only:
            conditions.append("is_active = 1")
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT job_search_configs.*, professional_profiles.name AS profile_name
                FROM job_search_configs
                LEFT JOIN professional_profiles ON professional_profiles.id = job_search_configs.profile_id
                {where}
                ORDER BY job_search_configs.created_at DESC
                """,
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    def get_job_search_config(self, config_id: int) -> dict[str, Any] | None:
        """busca e retorna job search config."""
        return self.get_record_by_id("job_search_configs", config_id)

    @property
    def source_config_fields(self) -> list[str]:
        """Executa a rotina source config fields deste modulo."""
        return [
            "name",
            "source_type",
            "url",
            "niche",
            "country",
            "language",
            "frequency",
            "selector_rule",
            "requires_api",
            "api_key_env",
            "daily_limit",
            "is_active",
            "notes",
            "created_at",
            "updated_at",
        ]

    def create_source_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de source config."""
        return self._insert_record("source_configs", self.source_config_fields, payload)

    def update_source_config(self, source_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de source config."""
        return self._update_record("source_configs", source_id, self.source_config_fields, payload)

    def list_source_configs(self, active_only: bool = False, source_type: str | None = None) -> list[dict[str, Any]]:
        """lista registros de source configs."""
        conditions: list[str] = []
        params: list[Any] = []
        if active_only:
            conditions.append("is_active = 1")
        if source_type:
            conditions.append("LOWER(source_type) = ?")
            params.append(source_type.lower())
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(f"SELECT * FROM source_configs {where} ORDER BY name ASC", params).fetchall()
        return self._rows_to_dicts(rows)

    def get_source_config(self, source_id: int) -> dict[str, Any] | None:
        """busca e retorna source config."""
        return self.get_record_by_id("source_configs", source_id)

    def create_news_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de news item."""
        fields = [
            "profile_id",
            "title",
            "source",
            "url",
            "published_at",
            "collected_at",
            "summary",
            "raw_content",
            "relevance_score",
            "risk_level",
            "market_impact",
            "profile_connection",
            "recommendation",
            "status",
        ]
        data = {**payload, "collected_at": payload.get("collected_at") or self._now_iso()}
        return self._insert_record("news_items", fields, data)

    def update_news_item(self, news_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de news item."""
        fields = [
            "profile_id",
            "title",
            "source",
            "url",
            "published_at",
            "summary",
            "raw_content",
            "relevance_score",
            "risk_level",
            "market_impact",
            "profile_connection",
            "recommendation",
            "status",
        ]
        return self._update_record("news_items", news_id, fields, payload)

    def list_news_items(self, profile_id: int | None = None, min_score: int | None = None, status: str | None = None) -> list[dict[str, Any]]:
        """lista registros de news items."""
        conditions: list[str] = []
        params: list[Any] = []
        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)
        if min_score is not None:
            conditions.append("COALESCE(relevance_score, 0) >= ?")
            params.append(min_score)
        if status:
            conditions.append("status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM news_items {where} ORDER BY COALESCE(published_at, collected_at) DESC",
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    def get_news_item(self, news_id: int) -> dict[str, Any] | None:
        """busca e retorna news item."""
        return self.get_record_by_id("news_items", news_id)

    def save_ai_job_analysis(self, payload: dict[str, Any]) -> dict[str, Any]:
        """salva dados de ai job analysis."""
        fields = [
            "job_id",
            "profile_id",
            "score",
            "fit_level",
            "reason",
            "strengths",
            "gaps",
            "found_keywords",
            "missing_keywords",
            "recommended_action",
            "recruiter_message",
            "user_summary",
            "generates_linkedin_content",
            "post_idea",
            "created_at",
        ]
        data = {**payload, "created_at": payload.get("created_at") or self._now_iso()}
        return self._insert_record("ai_job_analysis", fields, data)

    def list_ai_job_analysis(self, profile_id: int | None = None, job_id: str | None = None) -> list[dict[str, Any]]:
        """lista registros de ai job analysis."""
        conditions: list[str] = []
        params: list[Any] = []
        if profile_id:
            conditions.append("profile_id = ?")
            params.append(profile_id)
        if job_id:
            conditions.append("job_id = ?")
            params.append(job_id)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT ai_job_analysis.*, professional_profiles.name AS profile_name, jobs.title AS job_title,
                       jobs.company_name AS company_name
                FROM ai_job_analysis
                LEFT JOIN professional_profiles ON professional_profiles.id = ai_job_analysis.profile_id
                LEFT JOIN jobs ON jobs.job_hash = ai_job_analysis.job_id
                {where}
                ORDER BY ai_job_analysis.created_at DESC
                """,
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    @property
    def content_draft_fields(self) -> list[str]:
        """Executa a rotina content draft fields deste modulo."""
        return [
            "profile_id",
            "source_type",
            "source_id",
            "platform",
            "title",
            "content",
            "short_version",
            "technical_version",
            "hashtags",
            "cta",
            "suggested_image",
            "fixed_comment",
            "risk_level",
            "status",
            "origin",
            "prompt_name",
            "prompt_version",
            "created_by",
            "approved_by",
            "copied_by",
            "created_at",
            "updated_at",
            "approved_at",
            "published_at",
            "copied_at",
            "rejection_reason",
        ]

    def create_content_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de content draft."""
        data = {
            "status": "DRAFT",
            "platform": "linkedin",
            "created_at": self._now_iso(),
            **payload,
        }
        return self._insert_record("content_drafts", self.content_draft_fields, data)

    def get_content_draft(self, draft_id: int) -> dict[str, Any] | None:
        """busca e retorna content draft."""
        return self.get_record_by_id("content_drafts", draft_id)

    def list_content_drafts(self, profile_id: int | None = None, status: str | None = None) -> list[dict[str, Any]]:
        """lista registros de content drafts."""
        conditions: list[str] = []
        params: list[Any] = []
        if profile_id:
            conditions.append("content_drafts.profile_id = ?")
            params.append(profile_id)
        if status:
            conditions.append("content_drafts.status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT content_drafts.*, professional_profiles.name AS profile_name
                FROM content_drafts
                LEFT JOIN professional_profiles ON professional_profiles.id = content_drafts.profile_id
                {where}
                ORDER BY content_drafts.created_at DESC
                """,
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    def update_content_draft(self, draft_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de content draft."""
        return self._update_record("content_drafts", draft_id, self.content_draft_fields, payload)

    def update_content_draft_status(
        self,
        draft_id: int,
        status: str,
        *,
        actor: str | None = None,
        rejection_reason: str | None = None,
    ) -> dict[str, Any] | None:
        """atualiza os dados de content draft status."""
        now = self._now_iso()
        payload: dict[str, Any] = {"status": status, "updated_at": now}
        if status == "APPROVED":
            payload["approved_at"] = now
            payload["approved_by"] = actor
        if status == "REJECTED":
            payload["rejection_reason"] = rejection_reason or ""
        if status == "COPIED":
            payload["copied_at"] = now
            payload["copied_by"] = actor
        if status == "PUBLISHED":
            payload["published_at"] = now
        return self.update_content_draft(draft_id, payload)

    @property
    def recruiter_target_fields(self) -> list[str]:
        """Executa a rotina recruiter target fields deste modulo."""
        return [
            "profile_id",
            "name",
            "target_type",
            "role",
            "company",
            "segment",
            "location",
            "profile_url",
            "reason",
            "priority",
            "connection_message",
            "followup_message",
            "comment_suggestion",
            "status",
            "last_interaction_at",
            "next_action_at",
            "notes",
            "created_at",
            "updated_at",
        ]

    def create_recruiter_target(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de recruiter target."""
        data = {"status": "A_MAPEAR", "created_at": self._now_iso(), **payload}
        return self._insert_record("recruiter_targets", self.recruiter_target_fields, data)

    def update_recruiter_target(self, target_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        """atualiza os dados de recruiter target."""
        return self._update_record("recruiter_targets", target_id, self.recruiter_target_fields, payload)

    def list_recruiter_targets(self, profile_id: int | None = None, status: str | None = None) -> list[dict[str, Any]]:
        """lista registros de recruiter targets."""
        conditions: list[str] = []
        params: list[Any] = []
        if profile_id:
            conditions.append("recruiter_targets.profile_id = ?")
            params.append(profile_id)
        if status:
            conditions.append("recruiter_targets.status = ?")
            params.append(status)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT recruiter_targets.*, professional_profiles.name AS profile_name
                FROM recruiter_targets
                LEFT JOIN professional_profiles ON professional_profiles.id = recruiter_targets.profile_id
                {where}
                ORDER BY
                    CASE recruiter_targets.priority WHEN 'alta' THEN 1 WHEN 'media' THEN 2 ELSE 3 END,
                    recruiter_targets.created_at DESC
                """,
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    def log_publishing_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        """executa o fluxo seguro de publicacao apenas quando permitido."""
        fields = [
            "content_draft_id",
            "platform",
            "action",
            "status",
            "request_payload",
            "response_payload",
            "error_message",
            "created_at",
        ]
        data = {**payload, "created_at": payload.get("created_at") or self._now_iso()}
        return self._insert_record("publishing_logs", fields, data)

    def list_publishing_logs(self, draft_id: int | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """lista registros de publishing logs."""
        where = "WHERE content_draft_id = ?" if draft_id else ""
        params: list[Any] = [draft_id] if draft_id else []
        params.append(limit)
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM publishing_logs {where} ORDER BY created_at DESC LIMIT ?",
                params,
            ).fetchall()
        return self._rows_to_dicts(rows)

    def log_ai_execution(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Executa a rotina log ai execution deste modulo."""
        fields = [
            "agent_name",
            "profile_id",
            "input_reference",
            "prompt_name",
            "model",
            "tokens_input",
            "tokens_output",
            "estimated_cost",
            "status",
            "error_message",
            "created_at",
        ]
        data = {**payload, "created_at": payload.get("created_at") or self._now_iso()}
        return self._insert_record("ai_execution_logs", fields, data)

    def list_ai_execution_logs(self, limit: int = 50) -> list[dict[str, Any]]:
        """lista registros de ai execution logs."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM ai_execution_logs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return self._rows_to_dicts(rows)

    def get_career_dashboard_summary(self) -> dict[str, int]:
        """busca e retorna career dashboard summary."""
        with self._connect() as connection:
            return {
                "total_jobs": connection.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
                "high_fit_jobs": connection.execute("SELECT COUNT(*) FROM ai_job_analysis WHERE score >= 70").fetchone()[0],
                "pending_drafts": connection.execute(
                    "SELECT COUNT(*) FROM content_drafts WHERE status IN ('DRAFT', 'REVIEW')"
                ).fetchone()[0],
                "relevant_news": connection.execute(
                    "SELECT COUNT(*) FROM news_items WHERE COALESCE(relevance_score, 0) >= 70"
                ).fetchone()[0],
                "strategic_contacts": connection.execute(
                    "SELECT COUNT(*) FROM recruiter_targets WHERE status NOT IN ('DESCARTADO')"
                ).fetchone()[0],
                "ai_logs": connection.execute("SELECT COUNT(*) FROM ai_execution_logs").fetchone()[0],
                "publishing_logs": connection.execute("SELECT COUNT(*) FROM publishing_logs").fetchone()[0],
            }

    def _serialize_job(self, job: JobRecord) -> dict[str, Any]:
        """Funcao interna que apoia sqlite em serialize job."""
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
        """Funcao interna que apoia sqlite em deserialize job."""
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
        """Executa a rotina upsert job deste modulo."""
        payload = self._serialize_job(job)
        with self._write_lock, self._connect() as connection:
            # Reinsere ou atualiza uma vaga mantendo o primeiro avistamento original.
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
        """busca e retorna job."""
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
        """lista registros de jobs."""
        # Cada filtro opcional adiciona uma condicao SQL parametrizada.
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
        # O campo de ordenacao vem de uma allowlist fixa para evitar SQL arbitrario.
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
        """atualiza os dados de job state."""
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
        """Executa a rotina start run deste modulo."""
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
        """Executa a rotina finish run deste modulo."""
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
        """Executa a rotina record source run deste modulo."""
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
        """lista registros de runs."""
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
        """lista registros de source runs."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT source_name, status, collected_count, duration_ms, error_message FROM source_runs WHERE run_id = ? ORDER BY id",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def latest_export_path(self) -> str | None:
        """Executa a rotina latest export path deste modulo."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT export_path FROM pipeline_runs WHERE export_path IS NOT NULL ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
        return row["export_path"] if row else None

    def get_search_profile(self, default_keywords: list[str]) -> list[str]:
        """busca e retorna search profile."""
        with self._connect() as connection:
            row = connection.execute("SELECT value_json FROM app_settings WHERE key = 'search_profile'").fetchone()
        if not row:
            return default_keywords
        payload = json.loads(row["value_json"] or "{}")
        keywords = [str(item).strip() for item in payload.get("keywords", []) if str(item).strip()]
        return keywords or default_keywords

    def save_search_profile(self, keywords: list[str]) -> list[str]:
        """salva dados de search profile."""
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
        """busca e retorna dashboard search controls."""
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
        """salva dados de dashboard search controls."""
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

    def get_app_setting(self, key: str, default: dict[str, Any] | None = None) -> dict[str, Any]:
        """busca e retorna app setting."""
        with self._connect() as connection:
            row = connection.execute("SELECT value_json FROM app_settings WHERE key = ?", (key,)).fetchone()
        if not row:
            return default or {}
        return json.loads(row["value_json"] or "{}")

    def save_app_setting(self, key: str, payload: dict[str, Any]) -> dict[str, Any]:
        """salva dados de app setting."""
        with self._write_lock, self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (key, json.dumps(payload, ensure_ascii=False)),
            )
            connection.commit()
        return payload

    def get_dashboard_summary(self, top_limit: int = 10) -> DashboardSummary:
        """busca e retorna dashboard summary."""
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
        """Executa a rotina reprocess candidates deste modulo."""
        query = "SELECT * FROM jobs"
        params: Iterable[Any] = ()
        if run_id:
            query += " WHERE last_run_id = ?"
            params = (run_id,)
        with self._connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [self._deserialize_job(row) for row in rows]
