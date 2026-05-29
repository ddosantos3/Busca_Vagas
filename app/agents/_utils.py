"""Modulo app/agents/_utils.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from app.core.utils import normalize_text, summarize_text


def read_value(record: Any, key: str, default: Any = "") -> Any:
    """Executa a rotina read value deste modulo."""
    if isinstance(record, dict):
        return record.get(key, default)
    return getattr(record, key, default)


def split_terms(value: str | list[str] | None) -> list[str]:
    """Executa a rotina split terms deste modulo."""
    if isinstance(value, list):
        raw_items = value
    else:
        raw_items = re.split(r"[\n,;|]+", value or "")
    cleaned: list[str] = []
    for item in raw_items:
        term = str(item).strip()
        if term and normalize_text(term) not in {normalize_text(existing) for existing in cleaned}:
            cleaned.append(term)
    return cleaned


def text_blob(*values: Any) -> str:
    """Executa a rotina text blob deste modulo."""
    return " ".join(str(value or "") for value in values)


def matched_terms(terms: list[str], content: str) -> list[str]:
    """Executa a rotina matched terms deste modulo."""
    normalized_content = normalize_text(content)
    matches = []
    for term in terms:
        normalized_term = normalize_text(term)
        if normalized_term and normalized_term in normalized_content:
            matches.append(term)
    return matches


def clamp_score(value: int) -> int:
    """Executa a rotina clamp score deste modulo."""
    return max(0, min(100, value))


def fit_level(score: int) -> str:
    """Executa a rotina fit level deste modulo."""
    if score >= 85:
        return "excelente"
    if score >= 70:
        return "alta"
    if score >= 40:
        return "media"
    return "baixa"


def risk_from_text(value: str) -> str:
    """Executa a rotina risk from text deste modulo."""
    normalized = normalize_text(value)
    risky = ["politica", "religiao", "demissao em massa", "fraude", "acusacao", "crise"]
    if any(term in normalized for term in risky):
        return "alto"
    sensitive = ["salario", "layoff", "reclamacao", "processo"]
    if any(term in normalized for term in sensitive):
        return "medio"
    return "baixo"


def recent_bonus(published_at: str | datetime | None, days: int = 7) -> bool:
    """Executa a rotina recent bonus deste modulo."""
    if not published_at:
        return False
    if isinstance(published_at, str):
        try:
            parsed = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
        except ValueError:
            return False
    else:
        parsed = published_at
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return (datetime.now(UTC) - parsed.astimezone(UTC)).days <= days


def make_summary(value: str, limit: int = 420) -> str:
    """Executa a rotina make summary deste modulo."""
    return summarize_text(value, limit=limit)
