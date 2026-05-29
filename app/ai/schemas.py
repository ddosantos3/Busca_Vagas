"""Modulo app/ai/schemas.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class ApprovalStatus(StrEnum):
    """Representa ApprovalStatus dentro da arquitetura do projeto."""
    DRAFT = "DRAFT"
    REVIEW = "REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    PUBLISHED = "PUBLISHED"
    COPIED = "COPIED"
    ARCHIVED = "ARCHIVED"
    ERROR = "ERROR"


class RiskLevel(StrEnum):
    """Representa RiskLevel dentro da arquitetura do projeto."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class NewsRecommendation(StrEnum):
    """Representa NewsRecommendation dentro da arquitetura do projeto."""
    DESCARTAR = "descartar"
    GUARDAR_REFERENCIA = "guardar_referencia"
    GERAR_POST = "gerar_post"
    PRIORIDADE_PUBLICACAO = "prioridade_publicacao"


class AIJobAnalysisResult(BaseModel):
    """Contrato de saida estruturada para o resultado de AIJobAnalysisResult."""
    job_id: str
    profile_id: str
    score: int = Field(ge=0, le=100)
    nivel_aderencia: str
    motivo: str
    pontos_fortes: list[str] = Field(default_factory=list)
    lacunas: list[str] = Field(default_factory=list)
    palavras_chave_encontradas: list[str] = Field(default_factory=list)
    palavras_chave_ausentes: list[str] = Field(default_factory=list)
    acao_recomendada: str
    mensagem_recrutador: str = ""
    resumo_para_usuario: str = ""
    gera_conteudo_linkedin: bool = False
    ideia_de_post: str = ""


class LinkedInContentResult(BaseModel):
    """Contrato de saida estruturada para o resultado de LinkedInContentResult."""
    titulo_interno: str
    texto_completo: str
    versao_curta: str
    versao_tecnica: str
    hashtags: list[str] = Field(default_factory=list)
    cta: str
    sugestao_imagem: str = ""
    origem_conteudo: str
    nivel_risco: RiskLevel = RiskLevel.LOW
    recomendacao_publicacao: str = "revisar"
    comentario_fixado_opcional: str = ""

    @field_validator("hashtags")
    @classmethod
    def limit_hashtags(cls, value: list[str]) -> list[str]:
        """Executa a rotina limit hashtags deste modulo."""
        cleaned = []
        for item in value:
            hashtag = item.strip()
            if not hashtag:
                continue
            if not hashtag.startswith("#"):
                hashtag = f"#{hashtag}"
            if hashtag not in cleaned:
                cleaned.append(hashtag)
        return cleaned[:6]


class NewsIntelligenceResult(BaseModel):
    """Contrato de saida estruturada para o resultado de NewsIntelligenceResult."""
    news_id: str
    title: str
    source: str = ""
    url: str = ""
    summary: str = ""
    market_impact: str = ""
    profile_connection: str = ""
    relevance_score: int = Field(ge=0, le=100)
    risk_level: str = "baixo"
    recommendation: NewsRecommendation
    post_draft: str = ""


class RecruiterStrategyResult(BaseModel):
    """Contrato de saida estruturada para o resultado de RecruiterStrategyResult."""
    target_type: str
    company: str = ""
    reason: str
    priority: str = "media"
    connection_message: str
    followup_message: str
    comment_suggestion: str
    manual_action_required: bool = True


class LLMExecutionMetadata(BaseModel):
    """Representa LLMExecutionMetadata dentro da arquitetura do projeto."""
    agent_name: str
    profile_id: int | None = None
    input_reference: str | None = None
    prompt_name: str | None = None
    model: str | None = None
    tokens_input: int = 0
    tokens_output: int = 0
    estimated_cost: str | None = None
    status: str = "success"
    error_message: str | None = None
