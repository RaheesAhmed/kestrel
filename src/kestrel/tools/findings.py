"""Findings ledger stored as JSONL."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from langchain_core.tools import tool

from kestrel.config import get_settings

SEVERITIES = ("critical", "high", "medium", "low", "info")


def load_findings() -> list[dict]:
    path = get_settings().findings_path
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def digest(limit: int = 20) -> str:
    rows = load_findings()
    if not rows:
        return "no findings recorded yet"
    recent = rows[-limit:]
    return "\n".join(
        f"- [{row.get('severity', '?')}] {row.get('title', '?')} @ "
        f"{row.get('target', '?')} ({row.get('id', '?')}, {row.get('status', '?')})"
        for row in recent
    )


def finding_id(title: str, target: str) -> str:
    return hashlib.sha256(f"{title}|{target}".encode()).hexdigest()[:12]


@tool
def save_finding(
    title: str,
    severity: str,
    target: str,
    evidence: str,
    remediation: str,
    status: str = "confirmed",
) -> str:
    """Record a validated finding in the engagement ledger.

    severity is one of critical, high, medium, low, info.
    """
    severity = severity.lower().strip()
    if severity not in SEVERITIES:
        return f"ERROR: severity must be one of {', '.join(SEVERITIES)}"

    settings = get_settings()
    settings.ensure_dirs()
    record = {
        "id": finding_id(title, target),
        "title": title,
        "severity": severity,
        "target": target,
        "evidence": evidence,
        "remediation": remediation,
        "status": status,
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    with settings.findings_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return f"saved {record['id']}: [{severity}] {title}"


@tool
def list_findings(limit: int = 25) -> str:
    """List the most recent findings from the ledger."""
    rows = load_findings()
    if not rows:
        return "no findings recorded yet"
    return "\n".join(
        json.dumps(row, ensure_ascii=False) for row in rows[-limit:]
    )
