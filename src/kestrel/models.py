"""OpenRouter model factory."""

from langchain_openrouter import ChatOpenRouter

from kestrel.config import get_settings


def build_model(
    role: str = "primary",
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> ChatOpenRouter:
    settings = get_settings()
    if not settings.openrouter_api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. Add it to .env or the environment."
        )

    name = settings.model
    if role == "fast" and settings.fast_model:
        name = settings.fast_model

    return ChatOpenRouter(
        model=name,
        api_key=settings.openrouter_api_key,
        temperature=settings.temperature if temperature is None else temperature,
        max_tokens=max_tokens,
        streaming=True,
        max_retries=2,
        request_timeout=settings.request_timeout,
        app_title="Kestrel",
        app_url="https://localhost",
    )
