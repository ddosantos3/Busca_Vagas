"""Modulo app/agents/approval_agent.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from app.ai.schemas import ApprovalStatus


class ApprovalAgent:
    """Centralizes valid human-in-the-loop transitions."""

    name = "approval_agent"

    allowed_transitions: dict[ApprovalStatus, set[ApprovalStatus]] = {
        ApprovalStatus.DRAFT: {ApprovalStatus.REVIEW, ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.ARCHIVED},
        ApprovalStatus.REVIEW: {ApprovalStatus.APPROVED, ApprovalStatus.REJECTED, ApprovalStatus.ARCHIVED},
        ApprovalStatus.APPROVED: {ApprovalStatus.COPIED, ApprovalStatus.PUBLISHED, ApprovalStatus.ARCHIVED},
        ApprovalStatus.REJECTED: {ApprovalStatus.DRAFT, ApprovalStatus.ARCHIVED},
        ApprovalStatus.COPIED: {ApprovalStatus.ARCHIVED},
        ApprovalStatus.PUBLISHED: {ApprovalStatus.ARCHIVED},
        ApprovalStatus.ARCHIVED: set(),
        ApprovalStatus.ERROR: {ApprovalStatus.DRAFT, ApprovalStatus.ARCHIVED},
    }

    def can_transition(self, current: str, target: str) -> bool:
        """verifica se e permitido transition."""
        current_status = ApprovalStatus(current)
        target_status = ApprovalStatus(target)
        return target_status in self.allowed_transitions[current_status]

    def validate_transition(self, current: str, target: str) -> None:
        """Executa a rotina validate transition deste modulo."""
        if not self.can_transition(current, target):
            raise ValueError(f"Transicao invalida: {current} -> {target}.")
