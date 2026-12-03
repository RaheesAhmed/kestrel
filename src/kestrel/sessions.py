"""Thread index for resumable sessions."""

import json
from datetime import UTC, datetime
from pathlib import Path


def load_threads(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8") or "[]")


def remember_thread(path: Path, thread_id: str, title: str) -> None:
    rows = [row for row in load_threads(path) if row.get("id") != thread_id]
    rows.append(
        {
            "id": thread_id,
            "title": title,
            "created": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )
    path.write_text(
        json.dumps(rows[-50:], ensure_ascii=False, indent=2), encoding="utf-8"
    )
