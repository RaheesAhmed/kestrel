"""Model spec parsing."""

from kestrel.models import split_spec


def test_known_prefix():
    assert split_spec("openrouter:anthropic/claude-sonnet-4.5") == (
        "openrouter",
        "anthropic/claude-sonnet-4.5",
    )


def test_provider_aliases():
    assert split_spec("google:gemini-2.5-flash")[0] == "google_genai"
    assert split_spec("gemini:gemini-2.5-flash")[0] == "google_genai"


def test_fallback_provider_for_bare_name():
    assert split_spec("gpt-4o-mini", "openai") == ("openai", "gpt-4o-mini")


def test_colon_inside_model_name_is_preserved():
    assert split_spec("llama3.2:3b", "ollama") == ("ollama", "llama3.2:3b")


def test_no_provider_known():
    assert split_spec("mystery-model") == (None, "mystery-model")
