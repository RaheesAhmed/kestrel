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
    streaming: bool = True,
    spec: str | None = None,
) -> BaseChatModel:
    settings = get_settings()
    if spec:
        provider, name = split_spec(spec, settings.model_provider)
    else:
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
    options["max_tokens"] = max_tokens or settings.max_output_tokens
    options["timeout"] = settings.llm_timeout
    options["max_retries"] = settings.llm_retries
    if not streaming:
        options["disable_streaming"] = True
    if provider == "openrouter":
        options["app_title"] = "Kestrel"
        options["app_url"] = "https://localhost"

    try:
        return _init(name, provider, temperature, options)
    except TypeError:
        for unsupported in ("timeout", "max_retries", "max_tokens", "disable_streaming"):
            options.pop(unsupported, None)
        return _init(name, provider, temperature, options)


def build_fallback(
    role: str = "primary",
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> BaseChatModel | None:
    settings = get_settings()
    if not settings.fallback_model:
        return None
    return build_model(
        role,
        temperature=temperature,
        max_tokens=max_tokens,
        spec=settings.fallback_model,
    )


def _init(name: str, provider: str | None, temperature: float | None, options: dict):
    settings = get_settings()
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
