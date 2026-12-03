"""Per-engagement memory stored as atomic JSON."""

from __future__ import annotations

import contextlib
import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

from kestrel.config import get_settings
from kestrel.trace import redact

KINDS = {
    "tech": "tech",
    "technology": "tech",
    "endpoint": "endpoints",
    "route": "endpoints",
    "auth": "auth",
    "note": "notes",
}

LESSON_CATEGORIES = (
    "failed_attempt",
    "false_positive",
    "blocked",
    "constraint",
    "technique",
)

MAX_EPISODES = 20
MAX_LESSONS = 50
MAX_VALUES = {"tech": 30, "endpoints": 50, "auth": 30, "notes": 30}
MAX_TEXT = 300


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def slug(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", (name or "default").lower()).strip("-")
    return cleaned or "default"


def memory_root() -> Path:
    return get_settings().home / "memory"


def memory_path(name: str | None = None, root: Path | None = None) -> Path:
    from kestrel.tools.scope import load_scope

    engagement = name or load_scope().engagement
    return (root or memory_root()) / f"{slug(engagement)}.json"


def empty(engagement: str) -> dict:
    return {
        "engagement": engagement,
        "updated_at": "",
        "hosts": {},
        "lessons": [],
        "episodes": [],
    }


def _normalise(data: dict, engagement: str) -> dict:
    base = empty(engagement)
    if not isinstance(data, dict):
        return base
    base["engagement"] = str(data.get("engagement") or engagement)
    base["updated_at"] = str(data.get("updated_at") or "")
    hosts = data.get("hosts")
    if isinstance(hosts, dict):
        for host, bucket in hosts.items():
            if not isinstance(bucket, dict):
                continue
            base["hosts"][str(host)] = {
                key: [str(item) for item in bucket.get(key) or []]
                for key in ("tech", "endpoints", "auth", "notes")
            }
    for key in ("lessons", "episodes"):
        rows = data.get(key)
        if isinstance(rows, list):
            base[key] = [row for row in rows if isinstance(row, dict)]
    return base


def load(name: str | None = None, root: Path | None = None) -> dict:
    from kestrel.tools.scope import load_scope

    engagement = name or load_scope().engagement
    path = memory_path(engagement, root)
    if not path.exists():
        return empty(engagement)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        with contextlib.suppress(OSError):
            os.replace(path, path.with_suffix(".bad"))
        return empty(engagement)
    return _normalise(data, engagement)


def _save(data: dict, path: Path) -> None:
    data["updated_at"] = _now()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    os.replace(temp, path)


def _safe(text: str) -> str:
    return redact({"value": str(text)})["value"].strip()[:MAX_TEXT]


def add_asset(
    host: str,
    kind: str,
    value: str,
    name: str | None = None,
    root: Path | None = None,
) -> tuple[bool, str]:
    key = KINDS.get((kind or "").strip().lower())
    if key is None:
        kinds = ", ".join(sorted(set(KINDS.values())))
        return False, f"ERROR: kind must be one of {kinds}"
    from kestrel.tools.scope import host_in_scope

    host = (host or "").strip().lower()
    if not host_in_scope(host):
        return False, f"DENIED: host '{host}' is not in the engagement scope"
    value = _safe(value)
    if not value:
        return False, "ERROR: value is empty"
    data = load(name, root)
    bucket = data["hosts"].setdefault(
        host, {"tech": [], "endpoints": [], "auth": [], "notes": []}
    )
    values = bucket[key]
    if any(item.lower() == value.lower() for item in values):
        return False, f"already remembered: {value}"
    values.append(value)
    if len(values) > MAX_VALUES[key]:
        del values[: len(values) - MAX_VALUES[key]]
    _save(data, memory_path(name, root))
    return True, f"remembered {kind} for {host}: {value}"


def add_lesson(
    category: str,
    text: str,
    host: str = "",
    name: str | None = None,
    root: Path | None = None,
) -> tuple[bool, str]:
    category = (category or "").strip().lower()
    if category not in LESSON_CATEGORIES:
        return False, f"ERROR: category must be one of {', '.join(LESSON_CATEGORIES)}"
    from kestrel.tools.scope import host_in_scope

    host = (host or "").strip().lower()
    if host and not host_in_scope(host):
        return False, f"DENIED: host '{host}' is not in the engagement scope"
    text = _safe(text)
    if not text:
        return False, "ERROR: lesson text is empty"
    data = load(name, root)
    if any(
        row.get("host", "") == host
        and row.get("category") == category
        and str(row.get("text", "")).lower() == text.lower()
        for row in data["lessons"]
    ):
        return False, "already remembered"
    data["lessons"].append(
        {"at": _now(), "host": host, "category": category, "text": text}
    )
    data["lessons"] = data["lessons"][-MAX_LESSONS:]
    _save(data, memory_path(name, root))
    return True, f"lesson recorded ({category}): {text}"


def add_episode(
    record: dict,
    name: str | None = None,
    root: Path | None = None,
) -> None:
    request = _safe(str(record.get("request") or ""))
    activity = [
        _safe(str(item)) for item in record.get("activity") or [] if str(item).strip()
    ]
    if not request and not activity:
        return
    data = load(name, root)
    data["episodes"].append(
        {
            "at": _now(),
            "thread": str(record.get("thread") or ""),
            "request": request[:200],
            "activity": activity[:20],
            "outcome": _safe(str(record.get("outcome") or ""))[:200],
            "findings": [str(item) for item in record.get("findings") or []][:10],
        }
    )
    data["episodes"] = data["episodes"][-MAX_EPISODES:]
    _save(data, memory_path(name, root))
