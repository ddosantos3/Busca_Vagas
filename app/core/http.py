"""Fornece cliente HTTP resiliente usado pelos coletores externos."""

from __future__ import annotations

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


class ResilientHttpClient:
    """Representa ResilientHttpClient dentro da arquitetura do projeto."""
    def __init__(self) -> None:
        """Funcao interna que apoia http em init."""
        self.client = httpx.Client(
            follow_redirects=True,
            timeout=httpx.Timeout(20.0, connect=10.0),
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; BuscadorVagas/1.0; +https://localhost)",
                "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
            },
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=6),
        retry=retry_if_exception_type(httpx.RequestError),
        reraise=True,
    )
    def get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        """Executa a rotina get deste modulo."""
        response = self.client.get(url, params=params)
        response.raise_for_status()
        return response

    def close(self) -> None:
        """Executa a rotina close deste modulo."""
        self.client.close()

