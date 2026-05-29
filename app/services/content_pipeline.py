"""Modulo app/services/content_pipeline.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents.linkedin_content_agent import LinkedInContentAgent
from app.repositories.sqlite import SQLiteRepository


class ContentPipeline:
    """Pipeline que orquestra etapas de ContentPipeline."""
    def __init__(self, repository: SQLiteRepository, content_agent: LinkedInContentAgent | None = None) -> None:
        """Funcao interna que apoia content_pipeline em init."""
        self.repository = repository
        self.content_agent = content_agent or LinkedInContentAgent()

    def generate_manual_draft(self, profile_id: int, topic: str, context: str = "") -> dict[str, Any]:
        """gera generate manual draft como rascunho ou resposta estruturada."""
        profile = self.repository.get_professional_profile(profile_id)
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        result = self.content_agent.generate(
            profile=profile,
            source_type="manual",
            topic=topic,
            context=context or topic,
            origin="manual_topic",
        )
        draft = self.repository.create_content_draft(
            {
                "profile_id": profile_id,
                "source_type": "manual",
                "source_id": topic,
                "platform": "linkedin",
                "title": result.titulo_interno,
                "content": result.texto_completo,
                "short_version": result.versao_curta,
                "technical_version": result.versao_tecnica,
                "hashtags": " ".join(result.hashtags),
                "cta": result.cta,
                "suggested_image": result.sugestao_imagem,
                "fixed_comment": result.comentario_fixado_opcional,
                "risk_level": result.nivel_risco.value,
                "status": "DRAFT",
                "origin": result.origem_conteudo,
                "prompt_name": "post_linkedin.md",
                "prompt_version": "v1",
                "created_by": "system",
            }
        )
        self.repository.log_ai_execution(
            {
                "agent_name": self.content_agent.name,
                "profile_id": profile_id,
                "input_reference": topic,
                "prompt_name": "post_linkedin.md",
                "model": "heuristic",
                "status": "success",
            }
        )
        return draft

    def generate_comment_draft(self, profile_id: int, topic: str, context: str = "") -> dict[str, Any]:
        """gera generate comment draft como rascunho ou resposta estruturada."""
        profile = self.repository.get_professional_profile(profile_id)
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        comment = self.content_agent.generate_comment(profile=profile, post_topic=topic, context=context)
        draft = self.repository.create_content_draft(
            {
                "profile_id": profile_id,
                "source_type": "comment",
                "source_id": topic,
                "platform": "linkedin",
                "title": f"Comentario estrategico - {topic[:70]}",
                "content": comment,
                "short_version": comment,
                "technical_version": comment,
                "hashtags": "",
                "cta": "",
                "risk_level": "LOW",
                "status": "DRAFT",
                "origin": "manual_comment",
                "prompt_name": "comentario_estrategico.md",
                "prompt_version": "v1",
                "created_by": "system",
            }
        )
        self.repository.log_ai_execution(
            {
                "agent_name": self.content_agent.name,
                "profile_id": profile_id,
                "input_reference": topic,
                "prompt_name": "comentario_estrategico.md",
                "model": "heuristic",
                "status": "success",
            }
        )
        return draft
