"""Append-only session trace."""

import json
from datetime import UTC, datetime
from pathlib import Path


class Tracer:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event: dict) -> None:
        record = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), **event}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
