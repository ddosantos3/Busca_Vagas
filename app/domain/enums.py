"""Declara enums de status usados no dominio de vagas, contatos e execucoes."""

from __future__ import annotations

from enum import StrEnum


class JobStatus(StrEnum):
    """Representa JobStatus dentro da arquitetura do projeto."""
    NOVA = "nova"
    EM_ANALISE = "em_analise"
    APLICADA = "aplicada"
    DESCARTADA = "descartada"
    ACOMPANHAR = "acompanhar"


class ContactStatus(StrEnum):
    """Representa ContactStatus dentro da arquitetura do projeto."""
    CONFIRMADO = "email_confirmado"
    DOMINIO_IDENTIFICADO = "dominio_identificado"
    NAO_ENCONTRADO = "contato_nao_encontrado"


class RunStatus(StrEnum):
    """Representa RunStatus dentro da arquitetura do projeto."""
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"

