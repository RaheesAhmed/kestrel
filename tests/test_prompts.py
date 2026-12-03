"""Prompt assets and composition."""

import pytest

from kestrel.prompts.loader import load, role_prompt, system_prompt

ROLES = ("supervisor", "recon", "web", "analyst", "reporter")


@pytest.mark.parametrize("role", ROLES)
def test_role_prompt_has_scope_and_guidance(role):
    text = role_prompt(role, "engagement: demo", "no findings recorded yet")
    assert "engagement: demo" in text
    assert len(text) > 1_500


def test_system_prompt_has_evidence_standard():
    text = system_prompt("engagement: demo", "none")
    lowered = text.lower()
    assert "evidence standard" in lowered
    assert "severity rubric" in lowered


def test_supervisor_enforces_json_contract():
    text = load("supervisor")
    assert '"next"' in text
    assert "Return only JSON" in text
