from __future__ import annotations

from app.domain.models import DashboardSummary
from app.repositories.sqlite import SQLiteRepository


class AnalyticsService:
    def __init__(self, repository: SQLiteRepository) -> None:
        self.repository = repository

    def summary(self) -> DashboardSummary:
        return self.repository.get_dashboard_summary()
