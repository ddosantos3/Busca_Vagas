"""Monta a lista de coletores disponiveis a partir da configuracao."""

from __future__ import annotations

from app.collectors.geekhunter import GeekHunterCollector
from app.collectors.linkedin import LinkedInCollector
from app.collectors.michael_page import MichaelPageCollector
from app.collectors.remotar import RemotarCollector
from app.collectors.restricted import RestrictedCollector
from app.collectors.robert_half import RobertHalfCollector
from app.core.config import AppConfig
from app.core.http import ResilientHttpClient


def build_collectors(app_config: AppConfig, http_client: ResilientHttpClient):
    """monta collectors a partir dos dados disponiveis."""
    collector_map = {
        "linkedin": LinkedInCollector,
        "geekhunter": GeekHunterCollector,
        "michaelpage": MichaelPageCollector,
        "roberthalf": RobertHalfCollector,
        "remotar": RemotarCollector,
        "otta": RestrictedCollector,
        "wellfound": RestrictedCollector,
    }
    collectors = []
    for source_config in app_config.sources:
        collector_cls = collector_map.get(source_config.name)
        if collector_cls and source_config.enabled:
            collectors.append(collector_cls(app_config, source_config, http_client))
    return collectors
