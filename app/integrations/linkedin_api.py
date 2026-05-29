from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_runtime_settings


class OfficialLinkedInClient:
    """Official LinkedIn publishing client.

    It intentionally does not automate browser actions, connections, comments or
    direct messages. Publishing is disabled unless explicitly configured.
    """

    def __init__(self) -> None:
        self.settings = get_runtime_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.enable_linkedin_publishing and self.settings.linkedin_access_token)

    def publish_text(self, content: str) -> dict[str, Any]:
        if not self.is_configured:
            return {
                "status": "manual_required",
                "message": "API oficial do LinkedIn nao configurada. Use o fluxo manual de copiar.",
            }
        # Placeholder safe by design: the exact LinkedIn endpoint and person URN
        # depend on OAuth scopes and account metadata not present in local config.
        headers = {"Authorization": f"Bearer {self.settings.linkedin_access_token}"}
        return {
            "status": "not_implemented",
            "message": "Token encontrado, mas publicacao oficial requer configuracao de URN e permissoes OAuth.",
            "request_preview": {"headers": {"Authorization": "Bearer ***"}, "content_length": len(content)},
            "http_client": httpx.__name__,
            "headers_runtime": bool(headers),
        }
