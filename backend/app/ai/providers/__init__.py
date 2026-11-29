"""Provider factory — switch models without redesigning the app."""
from ...core.config import settings
from .base import (
    GenerateRequest,
    GenerateResponse,
    LLMProvider,
    PersonaHint,
    ProviderError,
)
from .openai_compatible import OpenAICompatibleProvider
from .stub import StubProvider

__all__ = [
    "GenerateRequest",
    "GenerateResponse",
    "LLMProvider",
    "OpenAICompatibleProvider",
    "PersonaHint",
    "ProviderError",
    "StubProvider",
    "get_provider",
]


def get_provider(name: str | None = None, model: str | None = None) -> LLMProvider:
    resolved = (name or settings.llm_provider or "stub").lower()
    if resolved == "stub":
        return StubProvider()
    if resolved == "openai":
        return OpenAICompatibleProvider(model=model or "")
    if resolved == "ollama":
        # Ollama exposes an OpenAI-compatible endpoint and ignores the key.
        provider = OpenAICompatibleProvider(
            api_key=settings.ollama_api_key,
            base_url=settings.ollama_base_url,
            model=model or settings.ollama_model,
        )
        provider.name = "ollama"  # provenance: resolved branch, not wire format
        return provider
    raise ValueError(f"unknown LLM provider: {resolved}")
