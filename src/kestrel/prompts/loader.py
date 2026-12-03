"""Prompt loading and composition."""

from functools import lru_cache
from pathlib import Path

from kestrel.skills.loader import index as skill_index

_PROMPT_DIR = Path(__file__).parent


@lru_cache
def load(name: str) -> str:
    return (_PROMPT_DIR / f"{name}.md").read_text(encoding="utf-8").strip()


def system_prompt(scope_text: str, digest: str) -> str:
    return load("system").format(scope=scope_text or "not configured", digest=digest)


def role_prompt(name: str, scope_text: str, digest: str) -> str:
    text = f"{system_prompt(scope_text, digest)}\n\n---\n\n{load(name)}"
    skills = skill_index(name)
    if skills:
        text += (
            "\n\n## Skills\n\nLoad the matching skill with `load_skill` before a "
            f"complex test:\n\n{skills}"
        )
    return text
