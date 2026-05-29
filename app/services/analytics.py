"""Modulo app/services/analytics.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from app.domain.models import DashboardSummary
from app.repositories.sqlite import SQLiteRepository


class AnalyticsService:
    """Servico de aplicacao responsavel por coordenar regras de AnalyticsService."""
    def __init__(self, repository: SQLiteRepository) -> None:
        """Funcao interna que apoia analytics em init."""
        self.repository = repository

    def summary(self) -> DashboardSummary:
        """Executa a rotina summary deste modulo."""
        return self.repository.get_dashboard_summary()
