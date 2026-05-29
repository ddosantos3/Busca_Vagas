"""Configura logs estruturados para pipeline, scheduler e servicos."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.core.config import get_runtime_settings


class KeyValueFormatter(logging.Formatter):
    """Representa KeyValueFormatter dentro da arquitetura do projeto."""
    def format(self, record: logging.LogRecord) -> str:
        """Executa a rotina format deste modulo."""
        base = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "context"):
            base["context"] = getattr(record, "context")
        if record.exc_info:
            base["exception"] = self.formatException(record.exc_info)
        return " | ".join(f"{key}={value}" for key, value in base.items())


def configure_logging() -> None:
    """Executa a rotina configure logging deste modulo."""
    settings = get_runtime_settings()
    log_dir = Path(settings.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    if root_logger.handlers:
        return

    root_logger.setLevel(settings.log_level.upper())
    formatter = KeyValueFormatter()

    console = logging.StreamHandler()
    console.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_dir / "application.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console)
    root_logger.addHandler(file_handler)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """busca e retorna logger."""
    configure_logging()
    return logging.getLogger(name)
