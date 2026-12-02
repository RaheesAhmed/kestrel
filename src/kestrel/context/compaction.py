"""Token-budgeted message compaction."""

from __future__ import annotations

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage


def estimate_tokens(messages: list[AnyMessage]) -> int:
    total = 0
    for message in messages:
        content = message.content
        if isinstance(content, list):
            content = " ".join(str(part) for part in content)
        total += len(str(content)) // 4
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            total += len(str(tool_calls)) // 4
    return total


def compact(messages: list[AnyMessage], budget: int) -> list[AnyMessage]:
    if not messages or estimate_tokens(messages) <= budget:
        return list(messages)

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

    dropped = len(messages) - len(kept)
    if not dropped:
        return kept
    notice = HumanMessage(
        content=f"[context] {dropped} earlier messages compacted to fit the budget."
    )
    return [notice, *kept]
