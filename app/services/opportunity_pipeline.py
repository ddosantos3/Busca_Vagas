"""Modulo app/services/opportunity_pipeline.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

import json
from typing import Any

from app.agents.career_orchestrator import CareerOrchestrator
from app.repositories.sqlite import SQLiteRepository


class OpportunityPipeline:
    """Pipeline que orquestra etapas de OpportunityPipeline."""
    def __init__(self, repository: SQLiteRepository, orchestrator: CareerOrchestrator | None = None) -> None:
        """Funcao interna que apoia opportunity_pipeline em init."""
        self.repository = repository
        self.orchestrator = orchestrator or CareerOrchestrator()

    def analyze_job(self, job_id: str, profile_id: int, search_config_id: int | None = None) -> dict[str, Any]:
        """analisa analyze job e devolve uma recomendacao estruturada."""
        job = self.repository.get_job(job_id)
        profile = self.repository.get_professional_profile(profile_id)
        if not job:
            raise ValueError("Vaga nao encontrada.")
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        search_config = self.repository.get_job_search_config(search_config_id) if search_config_id else None
        result = self.orchestrator.process_job(job, profile, search_config)
        analysis = result["analysis"]
        saved = self.repository.save_ai_job_analysis(
            {
                "job_id": analysis.job_id,
                "profile_id": int(analysis.profile_id or profile_id),
                "score": analysis.score,
                "fit_level": analysis.nivel_aderencia,
                "reason": analysis.motivo,
                "strengths": json.dumps(analysis.pontos_fortes, ensure_ascii=False),
                "gaps": json.dumps(analysis.lacunas, ensure_ascii=False),
                "found_keywords": json.dumps(analysis.palavras_chave_encontradas, ensure_ascii=False),
                "missing_keywords": json.dumps(analysis.palavras_chave_ausentes, ensure_ascii=False),
                "recommended_action": analysis.acao_recomendada,
                "recruiter_message": analysis.mensagem_recrutador,
                "user_summary": analysis.resumo_para_usuario,
                "generates_linkedin_content": int(analysis.gera_conteudo_linkedin),
                "post_idea": analysis.ideia_de_post,
            }
        )
        self.repository.log_ai_execution(
            {
                "agent_name": "job_fit_agent",
                "profile_id": profile_id,
                "input_reference": job_id,
                "prompt_name": "analise_vaga.md",
                "model": "heuristic",
                "status": "success",
            }
        )
        draft = None
        if result.get("content"):
            content = result["content"]
            draft = self.repository.create_content_draft(
                {
                    "profile_id": profile_id,
                    "source_type": "job",
                    "source_id": job_id,
                    "platform": "linkedin",
                    "title": content.titulo_interno,
                    "content": content.texto_completo,
                    "short_version": content.versao_curta,
                    "technical_version": content.versao_tecnica,
                    "hashtags": " ".join(content.hashtags),
                    "cta": content.cta,
                    "suggested_image": content.sugestao_imagem,
                    "fixed_comment": content.comentario_fixado_opcional,
                    "risk_level": content.nivel_risco.value,
                    "status": "DRAFT",
                    "origin": content.origem_conteudo,
                    "prompt_name": "post_linkedin.md",
                    "prompt_version": "v1",
                    "created_by": "system",
                }
            )
        if result.get("recruiter"):
            recruiter = result["recruiter"]
            self.repository.create_recruiter_target(
                {
                    "profile_id": profile_id,
                    "target_type": recruiter.target_type,
                    "company": recruiter.company,
                    "reason": recruiter.reason,
                    "priority": recruiter.priority,
                    "connection_message": recruiter.connection_message,
                    "followup_message": recruiter.followup_message,
                    "comment_suggestion": recruiter.comment_suggestion,
                    "status": "A_MAPEAR",
                }
            )
        return {"analysis": saved, "content_draft": draft}

    def analyze_recent_jobs(self, profile_id: int, min_original_score: int = 0, limit: int = 25) -> list[dict[str, Any]]:
        """analisa analyze recent jobs e devolve uma recomendacao estruturada."""
        jobs, _ = self.repository.list_jobs(min_score=min_original_score, valid_only=True, page=1, page_size=limit)
        return [self.analyze_job(job.job_hash, profile_id) for job in jobs]
