from __future__ import annotations

from typing import Any

from app.ai.schemas import ApprovalStatus
from app.integrations.linkedin_api import OfficialLinkedInClient


class PublishingAgent:
    """Publishes or prepares manual copy only after explicit approval."""

    name = "publishing_agent"

    def __init__(self, linkedin_client: OfficialLinkedInClient | None = None) -> None:
        self.linkedin_client = linkedin_client or OfficialLinkedInClient()

    def copy(self, draft: dict[str, Any]) -> dict[str, Any]:
        self._ensure_approved(draft)
        return {
            "action": "copy",
            "status": "success",
            "content": draft.get("content") or "",
            "message": "Conteudo aprovado liberado para copia manual.",
        }

    def publish_linkedin(self, draft: dict[str, Any]) -> dict[str, Any]:
        self._ensure_approved(draft)
        content = str(draft.get("content") or "")
        if len(content) > 3000:
            raise ValueError("Conteudo excede limite seguro de 3000 caracteres para LinkedIn.")
        return self.linkedin_client.publish_text(content)

    def _ensure_approved(self, draft: dict[str, Any]) -> None:
        if draft.get("status") != ApprovalStatus.APPROVED:
            raise ValueError("Nunca publicar ou copiar conteudo sem status APPROVED.")
