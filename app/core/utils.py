"""Agrupa utilitarios de texto, data, hash e extracao usados em varios modulos."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import UTC, datetime, timedelta
from email.utils import parseaddr
from html import unescape
from urllib.parse import urlparse

from dateutil import parser as date_parser
from zoneinfo import ZoneInfo

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def normalize_text(value: str | None) -> str:
    """normaliza text para comparacoes consistentes."""
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower().strip()


def compact_whitespace(value: str | None) -> str:
    """Executa a rotina compact whitespace deste modulo."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", unescape(value)).strip()


def parse_datetime(value: str | None, timezone: str = "America/Sao_Paulo") -> datetime | None:
    """interpreta datetime e devolve um valor normalizado."""
    if not value:
        return None
    try:
        parsed = date_parser.parse(value)
    except (ValueError, TypeError, OverflowError):
        return parse_relative_datetime(value, timezone)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(timezone))
    return parsed.astimezone(ZoneInfo(timezone))


def parse_relative_datetime(value: str | None, timezone: str = "America/Sao_Paulo") -> datetime | None:
    """interpreta relative datetime e devolve um valor normalizado."""
    if not value:
        return None
    text = normalize_text(value)
    now = datetime.now(ZoneInfo(timezone))
    patterns = [
        (r"(\d+)\s*hora", "hours"),
        (r"(\d+)\s*day", "days"),
        (r"(\d+)\s*dia", "days"),
        (r"(\d+)\s*week", "weeks"),
        (r"(\d+)\s*semana", "weeks"),
        (r"(\d+)\s*month", "days"),
        (r"(\d+)\s*mes", "days"),
        (r"(\d+)\s*minute", "minutes"),
        (r"(\d+)\s*minuto", "minutes"),
    ]
    for pattern, unit in patterns:
        match = re.search(pattern, text)
        if not match:
            continue
        value_as_int = int(match.group(1))
        if unit == "days" and ("month" in pattern or "mes" in pattern):
            value_as_int *= 30
        return now - timedelta(**{unit: value_as_int})
    if "hoje" in text or "today" in text:
        return now
    if "ontem" in text or "yesterday" in text:
        return now - timedelta(days=1)
    return None


def now_in_timezone(timezone: str) -> datetime:
    """Executa a rotina now in timezone deste modulo."""
    return datetime.now(ZoneInfo(timezone))


def stable_job_hash(source_name: str, title: str, company_name: str, detail_url: str, external_id: str | None = None) -> str:
    """Executa a rotina stable job hash deste modulo."""
    raw = "|".join(
        [
            normalize_text(source_name),
            normalize_text(title),
            normalize_text(company_name),
            normalize_text(detail_url),
            normalize_text(external_id or ""),
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]


def extract_emails(value: str | None) -> list[str]:
    """Executa a rotina extract emails deste modulo."""
    if not value:
        return []
    emails: list[str] = []
    for match in EMAIL_RE.findall(unescape(value)):
        parsed = parseaddr(match)[1]
        cleaned = parsed.strip().strip("\"'<>")
        cleaned = cleaned.removeprefix("x22")
        if cleaned and cleaned not in emails:
            emails.append(cleaned)
    return emails


def extract_domain_from_url(value: str | None) -> str | None:
    """Executa a rotina extract domain from url deste modulo."""
    if not value:
        return None
    parsed = urlparse(value)
    host = parsed.netloc.lower().strip()
    if not host:
        return None
    return host.removeprefix("www.")


def to_utc_iso(value: datetime | None) -> str | None:
    """Executa a rotina to utc iso deste modulo."""
    if value is None:
        return None
    return value.astimezone(UTC).isoformat()


def summarize_text(value: str | None, limit: int = 280) -> str:
    """Executa a rotina summarize text deste modulo."""
    text = compact_whitespace(value)
    if len(text) <= limit:
        return text
    return f"{text[: limit - 3].rstrip()}..."

