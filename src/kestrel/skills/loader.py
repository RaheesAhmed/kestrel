"""On-demand Markdown skill playbooks."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

_SKILL_DIR = Path(__file__).parent
_FRONT = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
MAX_OUTPUT = 9_000


def _parse(path: Path) -> dict | None:
    text = path.read_text(encoding="utf-8")
    match = _FRONT.match(text)
    if not match:
        return None
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return None
    roles = meta.get("roles") or []
    if isinstance(roles, str):
        roles = [item.strip() for item in roles.split(",")]
    name = str(meta.get("name") or path.stem)
    description = str(meta.get("description") or "").strip()
    if not _NAME.match(name) or not description:
        return None
    return {
        "name": name,
        "description": description,
        "roles": tuple(str(item) for item in roles),
        "body": text[match.end() :].strip(),
    }


@lru_cache
def catalog() -> tuple[dict, ...]:
    rows = [row for path in sorted(_SKILL_DIR.glob("*.md")) if (row := _parse(path))]
    return tuple(rows)


def index(role: str) -> str:
    lines = [
        f"- {row['name']} — {row['description']}"
        for row in catalog()
        if role in row["roles"]
    ]
    return "\n".join(lines)


def load(name: str) -> str:
    name = (name or "").strip().lower()
    if not _NAME.match(name):
        return "ERROR: invalid skill name"
    for row in catalog():
        if row["name"] == name:
            body = f"# Skill: {name}\n\n{row['body']}"
            if len(body) > MAX_OUTPUT:
                body = body[:MAX_OUTPUT] + "\n… (truncated)"
            return body
    available = ", ".join(row["name"] for row in catalog())
    return f"ERROR: unknown skill '{name}'. Available: {available}"
