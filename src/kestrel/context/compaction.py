"""Token-budgeted message compaction."""

from __future__ import annotations

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

TOOL_SHRINK_LIMIT = 2_000


def estimate_text(text: str) -> int:
    return len(text) // 4


def estimate_tokens(messages: list[AnyMessage]) -> int:
    total = 0
    for message in messages:
        content = message.content
        if isinstance(content, list):
            content = " ".join(str(part) for part in content)
        total += estimate_text(str(content))
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            total += estimate_text(str(tool_calls))
    return total


def shrink_tool_outputs(
    messages: list[AnyMessage], limit: int = TOOL_SHRINK_LIMIT
) -> list[AnyMessage]:
    shrunk: list[AnyMessage] = []
    for message in messages:
        content = message.content
        too_long = isinstance(content, str) and len(content) > limit
        if isinstance(message, ToolMessage) and too_long:
            head = content[: limit - 400]
            tail = content[-200:]
            content = f"{head}\n… [tool output trimmed] …\n{tail}"
            message = message.model_copy(update={"content": content})
        shrunk.append(message)
    return shrunk


def split(
    messages: list[AnyMessage], budget: int
) -> tuple[list[AnyMessage], list[AnyMessage]]:
    kept: list[AnyMessage] = []
    used = 0
    for message in reversed(messages):
        cost = estimate_tokens([message]) + 1
        if kept and used + cost > budget:
            break
        kept.append(message)
        used += cost
    kept.reverse()

    while kept and (
        isinstance(kept[0], ToolMessage)
        or (isinstance(kept[0], AIMessage) and getattr(kept[0], "tool_calls", None))
    ):
        kept.pop(0)

    older = messages[: len(messages) - len(kept)]
    return older, kept


def compact(messages: list[AnyMessage], budget: int) -> list[AnyMessage]:
    if not messages or estimate_tokens(messages) <= budget:
        return list(messages)

    older, kept = split(messages, budget)
    if not older:
        return kept
    notice = HumanMessage(
        content=f"[context] {len(older)} earlier messages compacted to fit the budget."
    )
    return [notice, *kept]
