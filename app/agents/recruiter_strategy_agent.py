"""Modulo app/agents/recruiter_strategy_agent.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents._utils import split_terms
from app.ai.schemas import RecruiterStrategyResult


class RecruiterStrategyAgent:
    """Suggests networking actions without executing them."""

    name = "recruiter_strategy_agent"

    def suggest(
        self,
        *,
        profile: dict[str, Any],
        target_type: str | None = None,
        company: str = "",
        role: str = "",
        reason: str = "",
    ) -> RecruiterStrategyResult:
        """Executa a rotina suggest deste modulo."""
        desired_roles = split_terms(profile.get("desired_roles"))
        skills = split_terms(profile.get("primary_skills"))[:4]
        resolved_target = target_type or self.default_target_type(profile)
        target_role = role or (desired_roles[0] if desired_roles else "oportunidades alinhadas")
        skill_text = ", ".join(skills) if skills else "minha experiencia profissional"
        company_part = f" na {company}" if company else ""
        reason_text = reason or f"Conexao estrategica para acompanhar oportunidades de {target_role}{company_part}."
        connection_message = (
            f"Ola! Vi seu trabalho relacionado a {target_role}{company_part} e achei interessante conectar. "
            f"Tenho experiencia com {skill_text} e estou acompanhando oportunidades onde esse contexto gere valor pratico."
        )
        followup = (
            "Obrigado por aceitar a conexao. Se fizer sentido, gostaria de acompanhar oportunidades ou conversas "
            f"ligadas a {target_role}, especialmente onde {skill_text} possa contribuir."
        )
        comment = (
            f"Otima leitura sobre {target_role}. Um ponto que costumo observar e como esse tema se conecta com "
            "processo, dados e execucao no dia a dia."
        )
        priority = "alta" if company or reason else "media"

        return RecruiterStrategyResult(
            target_type=resolved_target,
            company=company,
            reason=reason_text,
            priority=priority,
            connection_message=connection_message,
            followup_message=followup,
            comment_suggestion=comment,
            manual_action_required=True,
        )

    def default_target_type(self, profile: dict[str, Any]) -> str:
        """Executa a rotina default target type deste modulo."""
        area = str(profile.get("area") or "").lower()
        if "tecn" in area or "dados" in area:
            return "Tech Recruiter"
        if "produto" in area:
            return "Product Lead"
        if "design" in area:
            return "Design Manager"
        if "vendas" in area or "comercial" in area:
            return "Sales Manager"
        return "Recrutador"
