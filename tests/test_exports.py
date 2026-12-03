"""JSON and SARIF exports."""

import json

import pytest

from kestrel import config
from kestrel.exports import export_json, export_sarif
from kestrel.tools.findings import save_finding


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("KESTREL_HOME", str(tmp_path))
    config.get_settings.cache_clear()
    yield tmp_path
    config.get_settings.cache_clear()


def seed() -> None:
    save_finding.invoke(
        {
            "title": "Reflected XSS",
            "severity": "high",
            "target": "https://example.com/search",
            "evidence": "?q=<script>alert(1)</script>",
            "remediation": "Escape output",
        }
    )
    save_finding.invoke(
        {
            "title": "Missing HSTS",
            "severity": "medium",
            "target": "https://example.com",
            "evidence": "no strict-transport-security header",
            "remediation": "Add HSTS",
        }
    )


def test_json_export(home):
    seed()
    path = export_json()
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert path == home / "findings.json"
    assert [row["severity"] for row in rows] == ["high", "medium"]
    assert rows[0]["title"] == "Reflected XSS"


def test_sarif_export(home):
    seed()
    path = export_sarif()
    document = json.loads(path.read_text(encoding="utf-8"))
    run = document["runs"][0]
    assert document["version"] == "2.1.0"
    assert run["tool"]["driver"]["name"] == "Kestrel"
    levels = {result["ruleId"]: result["level"] for result in run["results"]}
    assert levels["kestrel/high"] == "error"
    assert levels["kestrel/medium"] == "warning"
    uri = run["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]
    assert uri["uri"] == "https://example.com/search"
