"""Modulo app/agents/linkedin_content_agent.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents._utils import make_summary, risk_from_text, split_terms
from app.ai.schemas import LinkedInContentResult, RiskLevel


class LinkedInContentAgent:
    """Generates LinkedIn-ready drafts that always require human approval."""

    name = "linkedin_content_agent"

    def generate(
        self,
        *,
        profile: dict[str, Any],
        source_type: str,
        topic: str,
        context: str,
        origin: str = "",
        cta: str | None = None,
    ) -> LinkedInContentResult:
        """gera generate como rascunho ou resposta estruturada."""
        profile_name = str(profile.get("name") or "perfil profissional")
        tone = str(profile.get("communication_tone") or "profissional, direto e humano")
        hashtags = split_terms(profile.get("default_hashtags"))[:6]
        if len(hashtags) < 3:
            hashtags = [*hashtags, "#Carreira", "#Aprendizado", "#Networking"][:6]

        opening = self._opening(source_type, topic)
        practical_connection = make_summary(context, limit=360) or topic
        final_cta = cta or "Faz sentido para o seu contexto profissional tambem?"
        full_text = (
            f"{opening}\n\n"
            f"O ponto central, para mim, e transformar esse tema em aplicacao pratica: {practical_connection}\n\n"
            "Quando a tecnologia aparece ligada a processo, suporte, dados e produto, ela deixa de ser discurso e vira "
            "ferramenta de decisao.\n\n"
            f"{final_cta}\n\n"
            f"{' '.join(hashtags[:6])}"
        )
        short_version = (
            f"{opening}\n\n"
            f"Principal conexao pratica: {make_summary(practical_connection, limit=180)}\n\n"
            f"{' '.join(hashtags[:4])}"
        )
        technical_version = (
            f"{opening}\n\n"
            "Leitura tecnica: vale observar requisitos, contexto operacional, dados disponiveis e impacto real antes de "
            "transformar qualquer tendencia em solucao.\n\n"
            f"Contexto: {practical_connection}\n\n"
            f"{final_cta}\n\n"
            f"{' '.join(hashtags[:6])}"
        )
        risk = risk_from_text(full_text)
        risk_level = RiskLevel.LOW if risk == "baixo" else RiskLevel.MEDIUM if risk == "medio" else RiskLevel.HIGH

        return LinkedInContentResult(
            titulo_interno=f"{topic[:80]} - {profile_name}",
            texto_completo=full_text,
            versao_curta=short_version,
            versao_tecnica=technical_version,
            hashtags=hashtags,
            cta=final_cta,
            sugestao_imagem="Imagem simples com o tema central, sem excesso de texto, destacando aplicacao pratica.",
            origem_conteudo=origin or source_type,
            nivel_risco=risk_level,
            recomendacao_publicacao="revisar_e_aprovar" if risk_level != RiskLevel.HIGH else "revisar_com_cautela",
            comentario_fixado_opcional="Complemento: a parte mais importante e conectar tecnologia com problema real.",
        )

    def generate_comment(self, *, profile: dict[str, Any], post_topic: str, context: str) -> str:
        """gera generate comment como rascunho ou resposta estruturada."""
        skills = split_terms(profile.get("primary_skills"))[:3]
        skill_text = ", ".join(skills) if skills else "experiencia pratica"
        return (
            f"Bom ponto sobre {post_topic}.\n"
            f"Na pratica, vejo esse tema conectado com {skill_text} quando existe clareza do problema antes da ferramenta.\n"
            "O ganho real costuma aparecer quando processo, dados e execucao caminham juntos."
        )

    def _opening(self, source_type: str, topic: str) -> str:
        """Funcao interna que apoia linkedin_content_agent em opening."""
        if source_type == "news":
            return f"Uma noticia sobre {topic} merece uma leitura pratica."
        if source_type == "job":
            return f"Uma vaga sobre {topic} mostra um sinal interessante do mercado."
        if source_type == "manual":
            return f"Tenho pensado sobre {topic} de um jeito bem pratico."
        return f"{topic} tem aparecido cada vez mais nas conversas de carreira."
