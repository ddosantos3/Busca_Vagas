"""Aplica regras de filtro configuraveis para aprovar ou descartar vagas."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.config import AppConfig
from app.core.utils import normalize_text, now_in_timezone
from app.domain.models import JobRecord


@dataclass(slots=True)
class FilterDecision:
    """Representa FilterDecision dentro da arquitetura do projeto."""
    is_valid: bool
    reasons: list[str]
    matched_keywords: list[str]
    discard_reason: str | None


class FilterEngine:
    """Representa FilterEngine dentro da arquitetura do projeto."""
    def __init__(self, app_config: AppConfig) -> None:
        """Funcao interna que apoia filter_engine em init."""
        self.config = app_config
        self.now = now_in_timezone(app_config.app.default_timezone)
        self.keyword_dictionary = self._build_keyword_dictionary()

    def _build_keyword_dictionary(self) -> dict[str, list[str]]:
        """Funcao interna que apoia filter_engine em build keyword dictionary."""
        dictionary: dict[str, list[str]] = {}
        for keyword in self.config.search.all_keywords:
            aliases = self.config.search.synonyms.get(keyword, [])
            expanded = {normalize_text(keyword), *(normalize_text(alias) for alias in aliases)}
            dictionary[keyword] = sorted(item for item in expanded if item)
        return dictionary

    def _match_keywords(self, haystack: str) -> list[str]:
        """Funcao interna que apoia filter_engine em match keywords."""
        matched: list[str] = []
        for canonical, variations in self.keyword_dictionary.items():
            if any(term in haystack for term in variations):
                matched.append(canonical)
        return matched

    def evaluate(self, job: JobRecord) -> FilterDecision:
        """Executa a rotina evaluate deste modulo."""
        now = now_in_timezone(self.config.app.default_timezone)
        reasons: list[str] = []
        body = normalize_text(
            " ".join(
                [
                    job.title,
                    job.company_name,
                    job.location_text or "",
                    job.description_summary or "",
                    job.description_text or "",
                    job.work_model or "",
                ]
            )
        )
        matched_keywords = self._match_keywords(body)
        if not matched_keywords:
            reasons.append("Nao corresponde ao dicionario de busca configurado.")

        if job.published_at:
            age_hours = (now - job.published_at).total_seconds() / 3600
            if age_hours > self.config.app.lookback_hours:
                reasons.append(f"Publicado ha mais de {self.config.app.lookback_hours} horas.")
        else:
            reasons.append("Data de publicacao indisponivel para aplicar janela temporal.")

        if self.config.filters.require_remote:
            work_model = normalize_text(job.work_model or "")
            if "remoto" not in work_model and "remote" not in work_model:
                if not (self.config.filters.allow_hybrid and ("hibrido" in work_model or "hybrid" in work_model)):
                    reasons.append("Nao atende a modalidade remota configurada.")

        brazil_context = job.brazil_context or any(term in body for term in map(normalize_text, self.config.filters.brazil_context_terms))
        language_context = any(term in body for term in map(normalize_text, self.config.filters.language_hints_pt))
        if not (brazil_context or language_context):
            reasons.append("Nao ha contexto Brasil/portugues suficiente.")

        if any(term in body for term in map(normalize_text, self.config.filters.excluded_seniority_terms)):
            reasons.append("Perfil junior/trainee/estagio fora do alvo.")

        if any(term in body for term in map(normalize_text, self.config.filters.negative_terms)):
            reasons.append("Termo negativo identificado no anuncio.")

        discard_reason = reasons[0] if reasons else None
        return FilterDecision(is_valid=not reasons, reasons=reasons, matched_keywords=matched_keywords, discard_reason=discard_reason)

    def apply(self, job: JobRecord) -> JobRecord:
        """Executa a rotina apply deste modulo."""
        decision = self.evaluate(job)
        job.keywords_matched = decision.matched_keywords
        job.filter_reasons = decision.reasons
        job.is_valid = decision.is_valid
        job.discard_reason = decision.discard_reason
        return job
