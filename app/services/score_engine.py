"""Calcula o score tradicional das vagas aprovadas pelo filtro."""

from __future__ import annotations

from app.core.config import AppConfig
from app.core.utils import normalize_text, now_in_timezone
from app.domain.models import JobRecord, ScoreBreakdownItem


class ScoreEngine:
    """Representa ScoreEngine dentro da arquitetura do projeto."""
    def __init__(self, app_config: AppConfig) -> None:
        """Funcao interna que apoia score_engine em init."""
        self.config = app_config
        self.now = now_in_timezone(app_config.app.default_timezone)

    def _add_rule(self, breakdown: list[ScoreBreakdownItem], rule_id: str, label: str, points: int, evidence: str) -> None:
        """Funcao interna que apoia score_engine em add rule."""
        breakdown.append(ScoreBreakdownItem(rule_id=rule_id, label=label, points=points, evidence=evidence))

    def score(self, job: JobRecord) -> JobRecord:
        """Executa a rotina score deste modulo."""
        now = now_in_timezone(self.config.app.default_timezone)
        breakdown: list[ScoreBreakdownItem] = []
        weights = self.config.score.weights
        body = normalize_text(
            " ".join(
                [
                    job.title,
                    job.company_name,
                    job.description_summary or "",
                    job.description_text or "",
                    job.location_text or "",
                    job.work_model or "",
                    job.seniority or "",
                ]
            )
        )

        if job.published_at and (now - job.published_at).total_seconds() <= self.config.score.freshness_hours * 3600:
            self._add_rule(breakdown, "recent_24h", "Publicada em menos de 24h", weights.recent_24h, "Data dentro da janela de agilidade.")

        preferred_companies = {normalize_text(company) for company in self.config.score.preferred_companies}
        preferred_categories = {normalize_text(category) for category in self.config.score.preferred_source_categories}
        if normalize_text(job.company_name) in preferred_companies or normalize_text(job.source_category) in preferred_categories:
            self._add_rule(
                breakdown,
                "strategic_context",
                "Empresa ou fonte estrategica",
                weights.strategic_context,
                f"Categoria {job.source_category} ou empresa priorizada.",
            )

        if job.remote_br:
            self._add_rule(breakdown, "remote_br", "Remoto com contexto Brasil", weights.remote_br, "Localizacao e contexto indicam remoto BR.")

        preferred_seniority_terms = {normalize_text(term) for term in self.config.filters.preferred_seniority_terms}
        if any(term in body for term in preferred_seniority_terms):
            self._add_rule(breakdown, "target_seniority", "Nivel pleno/senior aderente", weights.target_seniority, "Senioridade alvo detectada.")

        low_comp_terms = {normalize_text(term) for term in self.config.score.low_competition_keywords}
        if any(term in body for term in low_comp_terms) or (job.competition_signal and "first 25" in normalize_text(job.competition_signal)):
            self._add_rule(
                breakdown,
                "low_competition",
                "Baixa concorrencia ou nicho aderente",
                weights.low_competition,
                "Palavra-chave de nicho ou sinal de baixa concorrencia identificado.",
            )

        job.score_breakdown = breakdown
        job.score = sum(item.points for item in breakdown)
        job.score_summary = " | ".join(f"{item.label}: +{item.points}" for item in breakdown) if breakdown else "Sem bonus aplicavel."
        if job.score < self.config.score.min_score:
            job.is_valid = False
            job.discard_reason = f"Score abaixo do minimo configurado ({self.config.score.min_score})."
        else:
            job.is_valid = job.is_valid and True
        return job
