"""Append-only session trace with secret redaction."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path

SECRET_KEYS = {
    "authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "api-key",
    "token",
    "password",
    "secret",
    "access_token",
    "refresh_token",
}

_TEXT = re.compile(
    r"(?i)\b(authorization|set-cookie|cookie|x-api-key|api-key|password|secret|token)"
    r"\b(\s*[:=]\s*)([^\s,;\"']+)"
)


def redact_text(text: str) -> str:
    return _TEXT.sub(r"\1\2***", text)


def _redact_value(value, depth: int = 0):
    if depth > 6:
        return value
    if isinstance(value, dict):
        return {
            key: (
                "***"
                if str(key).lower() in SECRET_KEYS
                else _redact_value(item, depth + 1)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_value(item, depth + 1) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def redact(event: dict) -> dict:
    return _redact_value(event)


class Tracer:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: dict) -> None:
        stamp = datetime.now(UTC).isoformat(timespec="seconds")
        record = redact({"ts": stamp, **event})
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
