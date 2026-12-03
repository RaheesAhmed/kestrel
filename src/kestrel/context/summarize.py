"""Rolling summarisation middleware for graph context."""

from __future__ import annotations

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage

from kestrel.context.compaction import (
    compact,
    estimate_text,
    estimate_tokens,
    shrink_tool_outputs,
    split,
)
from kestrel.costs import METER, model_label
from kestrel.text import text_of
from kestrel.trace import redact, redact_text

SUMMARY_PROMPT = """You maintain the working memory of an authorized security assessment
agent. Merge the existing summary and the transcript into one brief. Keep only:
scope-relevant facts, confirmed observations with exact evidence, open hypotheses,
failed attempts and why they failed, the current plan, and user constraints. Drop
chatter, raw page bodies, and tool boilerplate. Use terse bullets. Maximum 250 words."""

MESSAGE_CLIP = 700
SUMMARY_LIMIT = 4_000


def _clip(message: AnyMessage) -> str:
    content = message.content
    if isinstance(content, list):
        content = " ".join(str(part) for part in content)
    text = str(content)[:MESSAGE_CLIP]
    role = type(message).__name__.removesuffix("Message").lower()
    calls = getattr(message, "tool_calls", None)
    if calls:
        text += f" tool_calls={calls}"
    return redact_text(f"{role}: {text}")


async def summarise(summary: str, older: list[AnyMessage], model) -> str:
    transcript = "\n".join(_clip(message) for message in older)
    request = [
        SystemMessage(SUMMARY_PROMPT),
        HumanMessage(
            content=(
                f"Existing summary:\n{summary or 'none'}\n\n"
                f"Transcript to merge:\n{transcript}"
            )
        ),
    ]
    response = await model.ainvoke(request)
    usage = getattr(response, "usage_metadata", None) or {}
    METER.record(
        model_label("fast"),
        int(usage.get("input_tokens") or 0),
        int(usage.get("output_tokens") or 0),
    )
    text = text_of(response.content).strip()
    return redact_text(text[:SUMMARY_LIMIT])


async def prepare(
    messages: list[AnyMessage],
    budget: int,
    summary: str,
    model=None,
) -> tuple[list[AnyMessage], str]:
    used = estimate_tokens(messages) + estimate_text(summary)
    if used <= budget:
        return list(messages), summary

    messages = shrink_tool_outputs(messages)
    older, kept = split(messages, budget)
    if not older:
        return kept, summary
    if model is None:
        return compact(messages, budget), summary

    try:
        merged = await summarise(summary, older, model)
    except Exception:  # noqa: BLE001 - degrade to plain compaction
        return compact(messages, budget), summary
    return kept, merged


def summary_block(summary: str) -> str:
    if not summary.strip():
        return ""
    safe = redact({"summary": summary})["summary"]
    return f"\n\n## Rolling summary\n{safe}"
