"""Modulo app/integrations/linkedin_api.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_runtime_settings


class OfficialLinkedInClient:
    """Cliente de publicacao via API oficial do LinkedIn.

    Ele nao automatiza navegador, conexoes, comentarios ou mensagens diretas.
    A publicacao permanece desabilitada ate configuracao explicita.
    """

    def __init__(self) -> None:
        """Funcao interna que apoia linkedin_api em init."""
        self.settings = get_runtime_settings()

    @property
    def is_configured(self) -> bool:
        """verifica se configured."""
        return bool(self.settings.enable_linkedin_publishing and self.settings.linkedin_access_token)

    def publish_text(self, content: str) -> dict[str, Any]:
        """executa o fluxo seguro de publicacao apenas quando permitido."""
        if not self.is_configured:
            return {
                "status": "manual_required",
                "message": "API oficial do LinkedIn nao configurada. Use o fluxo manual de copiar.",
            }
        # Placeholder seguro: endpoint e URN dependem dos escopos OAuth e metadados da conta.
        headers = {"Authorization": f"Bearer {self.settings.linkedin_access_token}"}
        return {
            "status": "not_implemented",
            "message": "Token encontrado, mas publicacao oficial requer configuracao de URN e permissoes OAuth.",
            "request_preview": {"headers": {"Authorization": "Bearer ***"}, "content_length": len(content)},
            "http_client": httpx.__name__,
            "headers_runtime": bool(headers),
        }
