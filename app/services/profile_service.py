from __future__ import annotations

from typing import Any

from app.repositories.sqlite import SQLiteRepository


class ProfileService:
    def __init__(self, repository: SQLiteRepository) -> None:
        self.repository = repository

    def list_profiles(self, active_only: bool = False) -> list[dict[str, Any]]:
        return self.repository.list_professional_profiles(active_only=active_only)

    def get_profile(self, profile_id: int | None = None) -> dict[str, Any]:
        profile = self.repository.get_professional_profile(profile_id) if profile_id else self.repository.get_default_profile()
        if not profile:
            raise ValueError("Perfil profissional nao encontrado.")
        return profile

    def create_profile(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not str(payload.get("name") or "").strip():
            raise ValueError("Nome do perfil e obrigatorio.")
        return self.repository.create_professional_profile(payload)

    def update_profile(self, profile_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        updated = self.repository.update_professional_profile(profile_id, payload)
        if not updated:
            raise ValueError("Perfil profissional nao encontrado.")
        return updated

    def set_default(self, profile_id: int) -> dict[str, Any]:
        updated = self.repository.set_default_profile(profile_id)
        if not updated:
            raise ValueError("Perfil profissional nao encontrado.")
        return updated
