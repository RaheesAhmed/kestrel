"""Prompt loading and composition."""

from functools import lru_cache
from pathlib import Path

_PROMPT_DIR = Path(__file__).parent


@lru_cache
def load(name: str) -> str:
    return (_PROMPT_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def system_prompt(scope_text: str, digest: str) -> str:
    return load("system").format(scope=scope_text or "not configured", digest=digest)


def role_prompt(name: str, scope_text: str, digest: str) -> str:
    return f"{system_prompt(scope_text, digest)}\n\n---\n\n{load(name)}"
