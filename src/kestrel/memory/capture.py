"""Deterministic turn capture for engagement memory."""

from __future__ import annotations

import re
from pathlib import Path

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

from kestrel.memory.store import add_episode

_SAVED = re.compile(r"saved ([0-9a-f]{12})")


def _request(messages: list[AnyMessage]) -> tuple[str, int]:
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if isinstance(message, HumanMessage):
            content = str(message.content)
            if not content.startswith("Task from supervisor:"):
                return content[:200], index
    return "", 0


def _activity(messages: list[AnyMessage]) -> tuple[list[str], list[str]]:
    items: list[str] = []
    findings: list[str] = []
    for message in messages:
        if isinstance(message, AIMessage):
            for call in getattr(message, "tool_calls", None) or []:
                args = call.get("args") or {}
                target = args.get("url") or args.get("host") or args.get("target") or ""
                items.append(f"{call.get('name')} {target}".strip())
        elif isinstance(message, ToolMessage):
            content = str(message.content)
            findings.extend(_SAVED.findall(content))
            first = content.strip().splitlines()[0] if content.strip() else ""
            items.append(first[:90])
    seen: set[str] = set()
    unique = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            unique.append(item)
    return unique, list(dict.fromkeys(findings))


def episode(
    messages: list[AnyMessage], thread: str, note: str
) -> dict:
    request, start = _request(messages)
    activity, findings = _activity(messages[start:])
    return {
        "thread": thread,
        "request": request,
        "activity": activity,
        "outcome": note[:200],
        "findings": findings,
    }


def record(
    messages: list[AnyMessage],
    thread: str,
    note: str,
    name: str | None = None,
    root: Path | None = None,
) -> dict:
    row = episode(messages, thread, note)
    add_episode(row, name, root)
    return row
