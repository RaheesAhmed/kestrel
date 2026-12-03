"""Token-capped engagement brief and detail recall."""

from __future__ import annotations

from pathlib import Path

from kestrel.config import get_settings
from kestrel.memory.store import load
from kestrel.trace import redact

DETAIL_LIMIT = 6_000
MAX_HOSTS = 8
MAX_LESSONS = 5
MAX_EPISODES = 3
MAX_FINDINGS = 5


def _host_line(host: str, bucket: dict) -> str:
    parts = []
    if bucket.get("tech"):
        parts.append("tech: " + ", ".join(bucket["tech"][-5:]))
    if bucket.get("endpoints"):
        parts.append(f"endpoints: {len(bucket['endpoints'])}")
    if bucket.get("auth"):
        parts.append("auth: " + "; ".join(bucket["auth"][-2:]))
    if bucket.get("notes"):
        parts.append("notes: " + "; ".join(bucket["notes"][-2:]))
    return f"- {host}" + (f" | {' | '.join(parts)}" if parts else "")


def _finding_line(row: dict) -> str:
    return (
        f"- [{row.get('severity', '?')}] {row.get('title', '?')} @ "
        f"{row.get('target', '?')} ({row.get('status', '?')})"
    )


def _clip(lines: list[str], limit_tokens: int) -> str:
    limit = max(200, limit_tokens * 4)
    kept = []
    used = 0
    for line in lines:
        if used + len(line) + 1 > limit:
            break
        kept.append(line)
        used += len(line) + 1
    if len(kept) < len(lines):
        kept.append("… (use recall_memory for detail)")
    return redact({"value": "\n".join(kept)})["value"]


def brief(
    name: str | None = None,
    root: Path | None = None,
    limit_tokens: int | None = None,
) -> str:
    from kestrel.tools.findings import load_findings

    data = load(name, root)
    findings = load_findings()
    lines = [f"## Engagement memory · {data['engagement']}"]

    hosts = list(data["hosts"].items())[-MAX_HOSTS:]
    if hosts:
        lines.append("hosts:")
        lines.extend(_host_line(host, bucket) for host, bucket in hosts)

    lessons = data["lessons"][-MAX_LESSONS:]
    if lessons:
        lines.append("lessons:")
        lines.extend(
            f"- [{row.get('category', '?')}] {row.get('host') or 'general'}: "
            f"{row.get('text', '?')}"
            for row in lessons
        )

    episodes = data["episodes"][-MAX_EPISODES:]
    if episodes:
        lines.append("recent turns:")
        for row in episodes:
            activity = "; ".join(row.get("activity") or [])[:120]
            outcome = row.get("outcome") or activity or "no outcome recorded"
            lines.append(
                f"- {str(row.get('at', ''))[:10]} {row.get('thread', '')}: "
                f"{row.get('request', '')} → {outcome}"
            )

    if findings:
        lines.append("findings:")
        lines.extend(_finding_line(row) for row in findings[-MAX_FINDINGS:])

    if len(lines) <= 1:
        return ""
    budget = (
        limit_tokens
        if limit_tokens is not None
        else get_settings().memory_brief_tokens
    )
    return _clip(lines, budget)


def detail(
    section: str = "all", name: str | None = None, root: Path | None = None
) -> str:
    section = (section or "all").strip().lower()
    if section == "brief":
        return brief(name, root) or "no engagement memory recorded yet"
    from kestrel.tools.findings import load_findings

    data = load(name, root)
    blocks: list[str] = []
    if section in {"all", "assets", "hosts"} and data["hosts"]:
        blocks.append("assets:")
        for host, bucket in data["hosts"].items():
            blocks.append(_host_line(host, bucket))
            for kind in ("endpoints", "notes"):
                blocks.extend(f"  {kind}: {item}" for item in bucket.get(kind, []))
    if section in {"all", "lessons"} and data["lessons"]:
        blocks.append("lessons:")
        blocks.extend(
            f"- [{row.get('category', '?')}] {row.get('host') or 'general'}: "
            f"{row.get('text', '?')}"
            for row in data["lessons"]
        )
    if section in {"all", "episodes"} and data["episodes"]:
        blocks.append("episodes:")
        for row in data["episodes"]:
            activity = "; ".join(row.get("activity") or [])
            blocks.append(
                f"- {row.get('at', '')} thread {row.get('thread', '')}: "
                f"{row.get('request', '')} → {row.get('outcome', '')} [{activity}]"
            )
    if section in {"all", "findings"}:
        findings = load_findings()
        if findings:
            blocks.append("findings:")
            blocks.extend(_finding_line(row) for row in findings)
    if not blocks:
        return "no engagement memory recorded yet"
    text = "\n".join(blocks)
    text = redact({"value": text})["value"]
    if len(text) > DETAIL_LIMIT:
        text = text[:DETAIL_LIMIT] + "\n… (truncated)"
    return text
