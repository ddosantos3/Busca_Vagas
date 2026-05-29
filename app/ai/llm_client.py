from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.core.config import get_runtime_settings


class LLMClient:
    """Thin optional wrapper around LangChain/OpenAI.

    The product must keep working in local/offline mode, so LangChain imports and
    OpenAI calls are lazy and only used when an API key exists.
    """

    def __init__(self, model: str | None = None, prompts_dir: str = "app/ai/prompts") -> None:
        self.settings = get_runtime_settings()
        self.model = model or self.settings.openai_model
        self.prompts_dir = Path(prompts_dir)

    @property
    def is_enabled(self) -> bool:
        return bool(self.settings.enable_ai_analysis and self.settings.openai_api_key)

    def load_prompt(self, prompt_name: str) -> str:
        prompt_path = self.prompts_dir / prompt_name
        if not prompt_path.suffix:
            prompt_path = prompt_path.with_suffix(".md")
        return prompt_path.read_text(encoding="utf-8")

    def count_tokens(self, value: str) -> int:
        try:
            import tiktoken

            encoding = tiktoken.encoding_for_model(self.model)
            return len(encoding.encode(value))
        except Exception:
            return max(1, len(value) // 4)

    def generate_text(self, prompt: str, variables: dict[str, Any] | None = None) -> str:
        if not self.is_enabled:
            raise RuntimeError("LLM desabilitado ou OPENAI_API_KEY ausente.")

        try:
            from langchain_core.prompts import ChatPromptTemplate
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise RuntimeError("Dependencias LangChain/OpenAI nao instaladas.") from exc

        chat_prompt = ChatPromptTemplate.from_messages([("system", prompt)])
        chain = chat_prompt | ChatOpenAI(model=self.model, temperature=0.2)
        response = chain.invoke(variables or {})
        return str(response.content)

    def generate_json(self, prompt: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        text = self.generate_text(prompt, variables)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Resposta do LLM nao retornou JSON valido.") from exc
