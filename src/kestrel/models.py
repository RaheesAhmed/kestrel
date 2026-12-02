"""Provider-agnostic chat model factory."""

from __future__ import annotations

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from kestrel.config import get_settings

_PROVIDER_ALIASES = {
    "google": "google_genai",
    "gemini": "google_genai",
    "xai": "xai",
    "mistral": "mistralai",
}

_PROVIDERS = {
    "openrouter",
    "openai",
    "anthropic",
    "google_genai",
    "groq",
    "ollama",
    "azure_openai",
    "bedrock",
    "bedrock_converse",
    "mistralai",
    "cohere",
    "fireworks",
    "together",
    "deepseek",
    "xai",
    "nvidia",
    "perplexity",
    "huggingface",
    "ibm",
}


def split_spec(spec: str, fallback: str = "") -> tuple[str | None, str]:
    value = spec.strip()
    if ":" in value:
        prefix, rest = value.split(":", 1)
        provider = _PROVIDER_ALIASES.get(prefix.strip().lower(), prefix.strip().lower())
        if rest.strip() and provider in _PROVIDERS:
            return provider, rest.strip()
    return (fallback.strip() or None), value


def build_model(
    role: str = "primary",
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> BaseChatModel:
    settings = get_settings()
    provider, name = split_spec(settings.model, settings.model_provider)
    if role == "fast" and settings.fast_model:
        provider, name = split_spec(
            settings.fast_model, settings.model_provider or provider or ""
        )

    if not settings.api_key and provider != "ollama":
        raise RuntimeError(
            "No model API key. Set KESTREL_API_KEY or OPENROUTER_API_KEY in .env."
        )

    options: dict = {}
    if settings.api_key and provider != "ollama":
        options["api_key"] = settings.api_key
    if settings.base_url:
        options["base_url"] = settings.base_url
    if max_tokens is not None:
        options["max_tokens"] = max_tokens
    if provider == "openrouter":
        options["app_title"] = "Kestrel"
        options["app_url"] = "https://localhost"

    return init_chat_model(
        name,
        model_provider=provider,
        temperature=settings.temperature if temperature is None else temperature,
        **options,
    )
