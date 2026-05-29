"""Modulo app/services/profile_service.py do projeto Busca_Vagas/Career Growth Copilot."""

from __future__ import annotations

from typing import Any

from app.repositories.sqlite import SQLiteRepository


class ProfileService:
    """Servico de aplicacao responsavel por coordenar regras de ProfileService."""
    def __init__(self, repository: SQLiteRepository) -> None:
        """Funcao interna que apoia profile_service em init."""
        self.repository = repository

    def list_profiles(self, active_only: bool = False) -> list[dict[str, Any]]:
        """lista registros de profiles."""
        return self.repository.list_professional_profiles(active_only=active_only)

    def get_profile(self, profile_id: int | None = None) -> dict[str, Any]:
        """busca e retorna profile."""
        profile = self.repository.get_professional_profile(profile_id) if profile_id else self.repository.get_default_profile()
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        return profile

    def create_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        """cria um novo registro de profile."""
        if not str(payload.get("name") or "").strip():
            raise ValueError("Nome do perfil e obrigatorio.")
        return self.repository.create_professional_profile(payload)

    def update_profile(self, profile_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        """atualiza os dados de profile."""
        updated = self.repository.update_professional_profile(profile_id, payload)
        if not updated:
            raise ValueError("Perfil profissional nao encontrado.")
        return updated

    def set_default(self, profile_id: int) -> dict[str, Any]:
        """define default."""
        updated = self.repository.set_default_profile(profile_id)
        if not updated:
            raise ValueError("Perfil profissional nao encontrado.")
        return updated
