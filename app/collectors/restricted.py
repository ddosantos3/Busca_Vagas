from __future__ import annotations

from app.collectors.base import BaseCollector, CollectorUnavailableError


class RestrictedCollector(BaseCollector):
    def collect_jobs(self) -> list:
        raise CollectorUnavailableError(
            f"A fonte {self.source_config.label} exige autenticação, redirect ou controles que não serão burlados nesta base inicial."
        )

