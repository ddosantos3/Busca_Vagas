"""Carrega variaveis de ambiente e configuracoes TOML tipadas da aplicacao."""

from __future__ import annotations

import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import AliasChoices, BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class RuntimeSettings(BaseSettings):
    """Modelo de configuracao que tipa os campos de RuntimeSettings."""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = Field(default="development", validation_alias=AliasChoices("APP_ENV", "ENV"))
    host: str = Field(default="127.0.0.1", validation_alias=AliasChoices("APP_HOST", "HOST"))
    port: int = Field(default=8000, validation_alias=AliasChoices("APP_PORT", "PORT"))
    log_level: str = Field(default="INFO", validation_alias=AliasChoices("APP_LOG_LEVEL", "LOG_LEVEL"))
    timezone: str = Field(default="America/Sao_Paulo", validation_alias=AliasChoices("APP_TIMEZONE", "TIMEZONE"))
    config_path: str = Field(default="config/defaults.toml", validation_alias=AliasChoices("APP_CONFIG_PATH", "CONFIG_PATH"))
    data_dir: str = Field(default="runtime/data", validation_alias=AliasChoices("APP_DATA_DIR", "DATA_DIR"))
    export_dir: str = Field(default="runtime/exports", validation_alias=AliasChoices("APP_EXPORT_DIR", "EXPORT_DIR"))
    log_dir: str = Field(default="runtime/logs", validation_alias=AliasChoices("APP_LOG_DIR", "LOG_DIR"))
    scheduler_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices("APP_SCHEDULER_ENABLED", "ENABLE_SCHEDULER"),
    )
    scheduler_cron: str | None = Field(default=None, validation_alias=AliasChoices("APP_SCHEDULER_CRON", "SCHEDULER_CRON"))
    database_url: str = "sqlite:///./runtime/data/buscador.db"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    langchain_tracing_v2: bool = False
    langchain_api_key: str | None = None
    langchain_project: str = "busca-vagas-career-copilot"
    linkedin_client_id: str | None = None
    linkedin_client_secret: str | None = None
    linkedin_redirect_uri: str | None = None
    linkedin_access_token: str | None = None
    news_api_key: str | None = None
    serpapi_api_key: str | None = None
    enable_linkedin_publishing: bool = False
    enable_ai_analysis: bool = True


class AppSection(BaseModel):
    """Modelo de configuracao que tipa os campos de AppSection."""
    project_name: str
    default_timezone: str
    lookback_hours: int = 48
    min_score_to_keep: int = 7
    max_results_per_source: int = 40
    manual_top_limit: int = 10


class SchedulerSection(BaseModel):
    """Modelo de configuracao que tipa os campos de SchedulerSection."""
    cron: str
    priority_windows: list[str] = Field(default_factory=list)


class SearchSection(BaseModel):
    """Modelo de configuracao que tipa os campos de SearchSection."""
    core_keywords: list[str] = Field(default_factory=list)
    long_tail_keywords: list[str] = Field(default_factory=list)
    synonyms: dict[str, list[str]] = Field(default_factory=dict)

    @property
    def all_keywords(self) -> list[str]:
        """Executa a rotina all keywords deste modulo."""
        return [*self.core_keywords, *self.long_tail_keywords]


class FilterSection(BaseModel):
    """Modelo de configuracao que tipa os campos de FilterSection."""
    require_remote: bool = True
    allow_hybrid: bool = False
    remote_terms: list[str] = Field(default_factory=list)
    remote_br_terms: list[str] = Field(default_factory=list)
    brazil_context_terms: list[str] = Field(default_factory=list)
    language_hints_pt: list[str] = Field(default_factory=list)
    excluded_seniority_terms: list[str] = Field(default_factory=list)
    negative_terms: list[str] = Field(default_factory=list)
    preferred_seniority_terms: list[str] = Field(default_factory=list)


class ScoreWeights(BaseModel):
    """Representa ScoreWeights dentro da arquitetura do projeto."""
    recent_24h: int = 3
    strategic_context: int = 2
    remote_br: int = 2
    target_seniority: int = 3
    low_competition: int = 3


class ScoreSection(BaseModel):
    """Modelo de configuracao que tipa os campos de ScoreSection."""
    min_score: int = 7
    freshness_hours: int = 24
    preferred_companies: list[str] = Field(default_factory=list)
    preferred_source_categories: list[str] = Field(default_factory=list)
    low_competition_keywords: list[str] = Field(default_factory=list)
    weights: ScoreWeights


class SourceConfig(BaseModel):
    """Modelo de configuracao que tipa os campos de SourceConfig."""
    name: str
    label: str
    category: str
    company_type: str
    strategic_relevance: str
    enabled: bool = True
    mode: str = "public"
    supports_detail: bool = False


class AppConfig(BaseModel):
    """Modelo de configuracao que tipa os campos de AppConfig."""
    app: AppSection
    scheduler: SchedulerSection
    search: SearchSection
    filters: FilterSection
    score: ScoreSection
    sources: list[SourceConfig] = Field(default_factory=list)

    def source_by_name(self, source_name: str) -> SourceConfig:
        """Executa a rotina source by name deste modulo."""
        for source in self.sources:
            if source.name == source_name:
                return source
        raise KeyError(f"Fonte nao encontrada: {source_name}")


@lru_cache(maxsize=1)
def get_runtime_settings() -> RuntimeSettings:
    """busca e retorna runtime settings."""
    return RuntimeSettings()


@lru_cache(maxsize=1)
def get_app_config() -> AppConfig:
    """busca e retorna app config."""
    settings = get_runtime_settings()
    config_path = Path(settings.config_path)
    with config_path.open("rb") as file_pointer:
        raw: dict[str, Any] = tomllib.load(file_pointer)

    if settings.scheduler_cron:
        raw.setdefault("scheduler", {})
        raw["scheduler"]["cron"] = settings.scheduler_cron

    return AppConfig.model_validate(raw)


def ensure_runtime_directories() -> None:
    """Executa a rotina ensure runtime directories deste modulo."""
    settings = get_runtime_settings()
    for path in [settings.data_dir, settings.export_dir, settings.log_dir]:
        Path(path).mkdir(parents=True, exist_ok=True)
