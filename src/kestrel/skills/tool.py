"""Agent-facing skill loader."""

from __future__ import annotations

from langchain_core.tools import tool

from kestrel.skills import loader


@tool
def load_skill(skill: str) -> str:
    """Load the full procedure for a skill listed in your prompt.

    Call this before a complex test type (xss, sqli, access-control, auth-session,
    ssrf) or a deliverable (report-evidence). One skill at a time.
    """
    return loader.load(skill)


SKILL_TOOLS = (load_skill,)
