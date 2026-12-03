"""Agent-facing memory tools."""

from __future__ import annotations

from langchain_core.tools import tool

from kestrel.memory import store
from kestrel.memory.brief import detail


@tool
def recall_memory(section: str = "all") -> str:
    """Read stored memory for this engagement.

    section: all, assets, lessons, episodes, findings or brief. Use it before
    re-testing a host to see what was already confirmed or ruled out.
    """
    return detail(section)


@tool
def remember_asset(host: str, kind: str, value: str) -> str:
    """Store a durable fact about an in-scope host.

    kind: tech, endpoint, auth or note. Use for confirmed stack, reachable routes,
    authentication requirements and other facts the next session should not rediscover.
    """
    ok, message = store.add_asset(host, kind, value)
    return message


@tool
def remember_lesson(category: str, text: str, host: str = "") -> str:
    """Store a reusable lesson from a test that failed or was ruled out.

    category: failed_attempt, false_positive, blocked, constraint or technique.
    Keep it to one line: what was tried, what happened, what to do instead.
    """
    ok, message = store.add_lesson(category, text, host)
    return message


MEMORY_TOOLS = (recall_memory, remember_asset, remember_lesson)
