"""JSON and SARIF exports of the findings ledger."""

from __future__ import annotations

import json
from pathlib import Path

from kestrel.config import get_settings
from kestrel.tools.findings import load_findings

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
SARIF_VERSION = "2.1.0"
LEVELS = {
    "critical": "error",
    "high": "error",
    "medium": "warning",
    "low": "note",
    "info": "note",
}


def export_json(path: Path | None = None) -> Path:
    settings = get_settings()
    target = path or settings.home / "findings.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(load_findings(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target


def export_sarif(path: Path | None = None) -> Path:
    settings = get_settings()
    target = path or settings.home / "findings.sarif"
    target.parent.mkdir(parents=True, exist_ok=True)

    rules: list[dict] = []
    seen: set[str] = set()
    results: list[dict] = []
    for row in load_findings():
        severity = str(row.get("severity", "info"))
        rule_id = f"kestrel/{severity}"
        if rule_id not in seen:
            seen.add(rule_id)
            rules.append(
                {
                    "id": rule_id,
                    "shortDescription": {"text": f"Kestrel {severity} finding"},
                }
            )
        target_uri = str(row.get("target") or "")
        results.append(
            {
                "ruleId": rule_id,
                "level": LEVELS.get(severity, "note"),
                "message": {"text": str(row.get("title") or "")},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": target_uri or "unknown"}
                        }
                    }
                ],
                "properties": {
                    "id": row.get("id"),
                    "status": row.get("status"),
                    "evidence": row.get("evidence"),
                    "remediation": row.get("remediation"),
                },
            }
        )

    document = {
        "version": SARIF_VERSION,
        "$schema": SARIF_SCHEMA,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Kestrel",
                        "version": "0.1.0",
                        "informationUri": "https://github.com/RaheesAhmed/kestrel",
                        "rules": rules,
                    }
                },
                "results": results,
            }
        ],
    }
    target.write_text(
        json.dumps(document, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target
