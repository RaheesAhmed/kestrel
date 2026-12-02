"""Provider-agnostic chat model factory."""

from __future__ import annotations

import difflib

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from kestrel.config import Settings, get_settings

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
    fallback = fallback.strip()
    if ":" in value:
        prefix, rest = (part.strip() for part in value.split(":", 1))
        provider = _PROVIDER_ALIASES.get(prefix.lower(), prefix.lower())
        if rest and provider in _PROVIDERS:
            return provider, rest
        tag_like = not prefix.isalpha() or fallback.lower() == "ollama"
        if not rest or tag_like:
            return (fallback or None), value
        close = difflib.get_close_matches(provider, sorted(_PROVIDERS), n=1)
        guess = f" Did you mean '{close[0]}'?" if close else ""
        raise RuntimeError(
            f"Unknown model provider '{prefix}'.{guess} Use 'provider:model', "
            f"for example groq:openai/gpt-oss-120b."
        )
    return (fallback or None), value


def api_key_for(provider: str | None, settings: Settings) -> str:
    if settings.api_key:
        return settings.api_key
    if provider == "openrouter":
        return settings.openrouter_api_key
    return ""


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

    options: dict = {}
    key = api_key_for(provider, settings)
    if key and provider != "ollama":
        options["api_key"] = key
    if settings.base_url:
        options["base_url"] = settings.base_url
    if max_tokens is not None:
        options["max_tokens"] = max_tokens
    if provider == "openrouter":
        options["app_title"] = "Kestrel"
        options["app_url"] = "https://localhost"

    try:
        return init_chat_model(
            name,
            model_provider=provider,
            temperature=settings.temperature if temperature is None else temperature,
            **options,
        )
    except ValueError as exc:
        if not provider or "Unsupported provider" not in str(exc):
            raise
        close = difflib.get_close_matches(provider, sorted(_PROVIDERS), n=1)
        guess = f" Did you mean '{close[0]}'?" if close else ""
        raise RuntimeError(
            f"Unknown model provider '{provider}'.{guess} Set KESTREL_MODEL as "
            f"'<provider>:<model>', e.g. groq:openai/gpt-oss-120b."
        ) from exc
