"""Modulo app/services/recruiter_pipeline.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents.recruiter_strategy_agent import RecruiterStrategyAgent
from app.repositories.sqlite import SQLiteRepository


class RecruiterPipeline:
    """Pipeline que orquestra etapas de RecruiterPipeline."""
    def __init__(self, repository: SQLiteRepository, recruiter_agent: RecruiterStrategyAgent | None = None) -> None:
        """Funcao interna que apoia recruiter_pipeline em init."""
        self.repository = repository
        self.recruiter_agent = recruiter_agent or RecruiterStrategyAgent()

    def suggest_target(
        self,
        profile_id: int,
        *,
        target_type: str | None = None,
        company: str = "",
        role: str = "",
        reason: str = "",
    ) -> dict[str, Any]:
        """Executa a rotina suggest target deste modulo."""
        profile = self.repository.get_professional_profile(profile_id)
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        suggestion = self.recruiter_agent.suggest(
            profile=profile,
            target_type=target_type,
            company=company,
            role=role,
            reason=reason,
        )
        target = self.repository.create_recruiter_target(
            {
                "profile_id": profile_id,
                "target_type": suggestion.target_type,
                "company": suggestion.company,
                "role": role,
                "reason": suggestion.reason,
                "priority": suggestion.priority,
                "connection_message": suggestion.connection_message,
                "followup_message": suggestion.followup_message,
                "comment_suggestion": suggestion.comment_suggestion,
                "status": "A_MAPEAR",
            }
        )
        self.repository.log_ai_execution(
            {
                "agent_name": self.recruiter_agent.name,
                "profile_id": profile_id,
                "input_reference": company or target_type or role,
                "prompt_name": "estrategia_networking.md",
                "model": "heuristic",
                "status": "success",
            }
        )
        return target
