"""Modulo app/services/approval_service.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import json
from typing import Any

from app.agents.approval_agent import ApprovalAgent
from app.agents.publishing_agent import PublishingAgent
from app.repositories.sqlite import SQLiteRepository


class ApprovalService:
    """Servico de aplicacao responsavel por coordenar regras de ApprovalService."""
    def __init__(
        self,
        repository: SQLiteRepository,
        approval_agent: ApprovalAgent | None = None,
        publishing_agent: PublishingAgent | None = None,
    ) -> None:
        """Funcao interna que apoia approval_service em init."""
        self.repository = repository
        self.approval_agent = approval_agent or ApprovalAgent()
        self.publishing_agent = publishing_agent or PublishingAgent()

    def transition(
        self,
        draft_id: int,
        target_status: str,
        *,
        actor: str | None = None,
        rejection_reason: str | None = None,
    ) -> dict[str, Any]:
        """Executa a rotina transition deste modulo."""
        draft = self.repository.get_content_draft(draft_id)
        if not draft:
            raise ValueError("Rascunho nao encontrado.")
        # Toda mudanca de status passa pelo agente para respeitar o fluxo human-in-the-loop.
        self.approval_agent.validate_transition(draft["status"], target_status)
        updated = self.repository.update_content_draft_status(
            draft_id,
            target_status,
            actor=actor,
            rejection_reason=rejection_reason,
        )
        if not updated:
            raise ValueError("Rascunho nao encontrado.")
        return updated

    def approve(self, draft_id: int, actor: str = "user") -> dict[str, Any]:
        """aprova o item informado dentro do fluxo human-in-the-loop."""
        return self.transition(draft_id, "APPROVED", actor=actor)

    def reject(self, draft_id: int, reason: str = "", actor: str = "user") -> dict[str, Any]:
        """rejeita o item informado registrando o motivo quando existir."""
        return self.transition(draft_id, "REJECTED", actor=actor, rejection_reason=reason)

    def archive(self, draft_id: int, actor: str = "user") -> dict[str, Any]:
        """arquiva o item informado sem executar acao externa."""
        return self.transition(draft_id, "ARCHIVED", actor=actor)

    def edit(self, draft_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """Executa a rotina edit deste modulo."""
        draft = self.repository.update_content_draft(draft_id, payload)
        if not draft:
            raise ValueError("Rascunho nao encontrado.")
        return draft

    def copy(self, draft_id: int, actor: str = "user") -> dict[str, Any]:
        """libera conteudo aprovado para copia manual e registro de log."""
        draft = self.repository.get_content_draft(draft_id)
        if not draft:
            raise ValueError("Rascunho nao encontrado.")
        # O PublishingAgent bloqueia copia quando o rascunho nao esta aprovado.
        result = self.publishing_agent.copy(draft)
        updated = self.repository.update_content_draft_status(draft_id, "COPIED", actor=actor)
        self.repository.log_publishing_action(
            {
                "content_draft_id": draft_id,
                "platform": draft.get("platform") or "linkedin",
                "action": "copy",
                "status": result["status"],
                "request_payload": json.dumps({"actor": actor}, ensure_ascii=False),
                "response_payload": json.dumps(result, ensure_ascii=False),
            }
        )
        return {"draft": updated, "publishing": result}

    def publish(self, draft_id: int, actor: str = "user") -> dict[str, Any]:
        """executa o fluxo seguro de publicacao apenas quando permitido."""
        draft = self.repository.get_content_draft(draft_id)
        if not draft:
            raise ValueError("Rascunho nao encontrado.")
        # Publicacao oficial fica centralizada para garantir aprovacao, limite e logs.
        result = self.publishing_agent.publish_linkedin(draft)
        status = "PUBLISHED" if result.get("status") == "success" else "APPROVED"
        updated = self.repository.update_content_draft_status(draft_id, status, actor=actor)
        self.repository.log_publishing_action(
            {
                "content_draft_id": draft_id,
                "platform": "linkedin",
                "action": "publish",
                "status": result.get("status", "unknown"),
                "request_payload": json.dumps({"actor": actor}, ensure_ascii=False),
                "response_payload": json.dumps(result, ensure_ascii=False),
            }
        )
        return {"draft": updated, "publishing": result}
