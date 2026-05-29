"""Modulo app/collectors/restricted.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from app.collectors.base import BaseCollector, CollectorUnavailableError


class RestrictedCollector(BaseCollector):
    """Coletor responsavel por buscar vagas na fonte RestrictedCollector."""
    def collect_jobs(self) -> list:
        """coleta dados externos e normaliza o resultado para o sistema."""
        raise CollectorUnavailableError(
            f"A fonte {self.source_config.label} exige autenticação, redirect ou controles que não serão burlados nesta base inicial."
        )

