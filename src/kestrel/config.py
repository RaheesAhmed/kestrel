"""Runtime settings loaded from environment and .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="KESTREL_", extra="ignore"
    )

    api_key: str = ""
    openrouter_api_key: str = Field(
        "",
        validation_alias=AliasChoices(
            "OPENROUTER_API_KEY", "KESTREL_OPENROUTER_API_KEY"
        ),
    )
    model: str = "openrouter:anthropic/claude-sonnet-4.5"
    model_provider: str = "openrouter"
    base_url: str = ""
    fast_model: str = ""
    fallback_model: str = ""
    temperature: float = 0.2
    max_steps: int = 8
    context_budget: int = 24_000
    request_timeout: float = 20.0
    llm_timeout: float = 60.0
    llm_retries: int = 2
    max_output_tokens: int = 4_096
    summary_tokens: int = 600
    memory_brief_tokens: int = 600
    price_input: float = 0.0
    price_output: float = 0.0
    scope_path: Path = Path("scope.yaml")
    home: Path = Path(".kestrel")

    def ensure_dirs(self) -> None:
        for child in ("sessions", "evidence", "memory"):
            (self.home / child).mkdir(parents=True, exist_ok=True)

    @property
    def findings_path(self) -> Path:
        return self.home / "findings.jsonl"

    @property
    def report_path(self) -> Path:
        return self.home / "report.md"


@lru_cache
def get_settings() -> Settings:
    return Settings()
