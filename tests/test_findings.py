"""Findings ledger behavior."""

import pytest

from kestrel import config
from kestrel.tools import findings


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("KESTREL_HOME", str(tmp_path / "kestrel"))
    config.get_settings.cache_clear()
    yield tmp_path
    config.get_settings.cache_clear()


def test_saves_and_reads_finding(home):
    result = findings.save_finding.invoke(
        {
            "title": "Missing HSTS",
            "severity": "Low",
            "target": "http://localhost",
            "evidence": "strict-transport-security header absent",
            "remediation": "Send Strict-Transport-Security.",
        }
    )
    assert result.startswith("saved ")
    rows = findings.load_findings()
    assert rows[0]["severity"] == "low"
    assert "Missing HSTS" in findings.digest()


def test_rejects_unknown_severity(home):
    result = findings.save_finding.invoke(
        {
            "title": "x",
            "severity": "urgent",
            "target": "http://localhost",
            "evidence": "",
            "remediation": "",
        }
    )
    assert result.startswith("ERROR")
    assert findings.load_findings() == []
