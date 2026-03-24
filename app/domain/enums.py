from __future__ import annotations

from enum import StrEnum


class JobStatus(StrEnum):
    NOVA = "nova"
    EM_ANALISE = "em_analise"
    APLICADA = "aplicada"
    DESCARTADA = "descartada"
    ACOMPANHAR = "acompanhar"


class ContactStatus(StrEnum):
    CONFIRMADO = "email_confirmado"
    DOMINIO_IDENTIFICADO = "dominio_identificado"
    NAO_ENCONTRADO = "contato_nao_encontrado"


class RunStatus(StrEnum):
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"

