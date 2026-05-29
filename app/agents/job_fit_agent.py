"""Modulo app/agents/job_fit_agent.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.agents._utils import clamp_score, fit_level, matched_terms, read_value, split_terms, text_blob
from app.ai.schemas import AIJobAnalysisResult


class JobFitAgent:
    """Calcula aderencia de uma vaga contra o perfil profissional selecionado."""

    name = "job_fit_agent"

    def analyze(self, job: Any, profile: dict[str, Any], search_config: dict[str, Any] | None = None) -> AIJobAnalysisResult:
        """analisa analyze e devolve uma recomendacao estruturada."""
        # Coleta os campos da vaga de forma tolerante para aceitar dicts ou modelos Pydantic.
        job_id = str(read_value(job, "job_hash") or read_value(job, "id") or "")
        title = str(read_value(job, "title") or "")
        company = str(read_value(job, "company_name") or "")
        work_model = str(read_value(job, "work_model") or "")
        location = str(read_value(job, "location_text") or "")
        seniority = str(read_value(job, "seniority") or "")
        description = text_blob(
            read_value(job, "description_text"),
            read_value(job, "description_summary"),
            title,
            company,
            work_model,
            location,
            seniority,
        )
        # Transforma campos textuais configuraveis em listas comparaveis.
        desired_roles = split_terms((search_config or {}).get("desired_roles") or profile.get("desired_roles"))
        primary_skills = split_terms(profile.get("primary_skills"))
        technologies = split_terms(profile.get("technologies"))
        positive_keywords = split_terms(profile.get("positive_keywords"))
        negative_keywords = split_terms((search_config or {}).get("excluded_words") or profile.get("negative_keywords"))
        blocked_companies = split_terms((search_config or {}).get("blocked_companies"))
        blocked_segments = split_terms(profile.get("blocked_segments"))
        target_segments = split_terms(profile.get("target_segments"))
        desired_work_model = str((search_config or {}).get("work_model") or profile.get("work_model") or "")
        desired_location = str((search_config or {}).get("location") or profile.get("location") or "")
        desired_seniority = str((search_config or {}).get("seniority") or profile.get("seniority_level") or "")

        found_roles = matched_terms(desired_roles, title)
        found_skills = matched_terms(primary_skills, description)
        found_technologies = matched_terms(technologies, description)
        found_positive = matched_terms(positive_keywords, description)
        found_segments = matched_terms(target_segments, description)
        found_negative = matched_terms(negative_keywords, description)
        found_blocked_segments = matched_terms(blocked_segments, description)

        # O score segue a regra hibrida solicitada: sinais positivos somam e riscos reduzem.
        score = 0
        strengths: list[str] = []
        gaps: list[str] = []

        if found_roles:
            # Cargo alinhado tem o maior peso porque indica aderencia direta ao objetivo.
            score += 25
            strengths.append(f"Cargo alinhado: {', '.join(found_roles[:3])}.")
        else:
            gaps.append("Cargo nao aparece diretamente entre os cargos desejados.")

        if found_skills:
            score += min(20, 5 * len(found_skills))
            strengths.append(f"Competencias principais encontradas: {', '.join(found_skills[:5])}.")
        else:
            gaps.append("Poucas competencias principais aparecem na descricao.")

        if found_segments:
            score += 15
            strengths.append(f"Segmento alinhado ao perfil: {', '.join(found_segments[:3])}.")

        if desired_work_model and desired_work_model.lower().split()[0] in work_model.lower():
            score += 15
            strengths.append("Modelo de trabalho compativel.")
        elif work_model:
            gaps.append(f"Modelo informado exige revisao: {work_model}.")

        if desired_seniority and any(part.strip().lower() in seniority.lower() for part in desired_seniority.replace("/", ",").split(",")):
            score += 10
            strengths.append("Senioridade parece compativel.")
        elif seniority:
            gaps.append(f"Senioridade informada: {seniority}.")

        if found_technologies:
            score += min(10, 3 * len(found_technologies))
            strengths.append(f"Tecnologias desejaveis encontradas: {', '.join(found_technologies[:5])}.")

        if desired_location and location and desired_location.lower().split()[0] in location.lower():
            score += 5

        if company and any(company.lower() == blocked.lower() for blocked in blocked_companies):
            score -= 20
            gaps.append("Empresa esta na lista bloqueada.")

        if found_blocked_segments:
            score -= 20
            gaps.append(f"Segmento bloqueado detectado: {', '.join(found_blocked_segments[:3])}.")

        if found_negative:
            # Termos negativos protegem contra vagas fora do posicionamento desejado.
            score -= 15
            gaps.append(f"Palavras de exclusao detectadas: {', '.join(found_negative[:5])}.")

        if "senior" in desired_seniority.lower() and "junior" in seniority.lower():
            score -= 15
            gaps.append("Senioridade abaixo do objetivo informado.")
        if "junior" in desired_seniority.lower() and ("senior" in seniority.lower() or "especialista" in seniority.lower()):
            score -= 15
            gaps.append("Senioridade pode estar acima do objetivo informado.")

        score = clamp_score(score)
        # Classificacao textual facilita leitura no dashboard sem interpretar numero bruto.
        level = fit_level(score)
        found_keywords = sorted({*found_roles, *found_skills, *found_technologies, *found_positive, *found_segments})
        missing_keywords = [term for term in [*desired_roles[:3], *primary_skills[:8]] if term not in found_keywords]

        if score >= 70:
            action = "candidatar"
        elif score >= 40:
            action = "avaliar_com_cautela"
        else:
            action = "descartar"

        recruiter_message = ""
        if action in {"candidatar", "avaliar_com_cautela"}:
            # Mensagem e apenas sugestao manual; nenhum envio automatico e feito.
            recruiter_message = (
                f"Ola! Vi a vaga de {title} na {company or 'empresa'} e me chamou atencao a conexao com "
                f"{', '.join(found_keywords[:4]) or 'minha experiencia profissional'}. Posso compartilhar mais contexto "
                "sobre minha experiencia e entender melhor os proximos passos?"
            )

        reason = (
            f"Aderencia {level} com score {score}. "
            f"Principais sinais: {', '.join(found_keywords[:6]) or 'poucos sinais objetivos encontrados'}."
        )
        post_idea = ""
        if score >= 70:
            post_idea = f"Aprendizados praticos sobre {', '.join(found_keywords[:3])} observados em vagas como {title}."

        return AIJobAnalysisResult(
            job_id=job_id,
            profile_id=str(profile.get("id") or ""),
            score=score,
            nivel_aderencia=level,
            motivo=reason,
            pontos_fortes=strengths,
            lacunas=gaps,
            palavras_chave_encontradas=found_keywords,
            palavras_chave_ausentes=missing_keywords[:8],
            acao_recomendada=action,
            mensagem_recrutador=recruiter_message,
            resumo_para_usuario=(
                f"{title} em {company or 'empresa nao informada'} ficou com aderencia {level}. "
                f"Acao sugerida: {action.replace('_', ' ')}."
            ),
            gera_conteudo_linkedin=score >= 70,
            ideia_de_post=post_idea,
        )
