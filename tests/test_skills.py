"""Skill catalog, prompt index and loader."""

from kestrel.prompts.loader import role_prompt
from kestrel.skills import catalog, index, load
from kestrel.skills.tool import load_skill


def test_catalog_is_populated_and_well_formed():
    rows = catalog()
    assert len(rows) >= 10
    names = {row["name"] for row in rows}
    assert {"xss", "sqli", "access-control", "report-evidence"} <= names
    for row in rows:
        assert row["roles"], row["name"]
        assert row["description"], row["name"]
        assert row["body"], row["name"]


def test_index_filters_by_role():
    web = index("web")
    assert "xss" in web and "access-control" in web
    assert "report-evidence" not in web and "headers-tls" not in web
    recon = index("recon")
    assert "recon-surface" in recon and "openapi-js" in recon
    assert "xss" not in recon
    assert index("supervisor") == ""


def test_load_returns_body_and_rejects_bad_names():
    body = load("xss")
    assert body.startswith("# Skill: xss")
    assert "alert" in body.lower()
    assert load("../xss").startswith("ERROR")
    assert load("unknown-skill").startswith("ERROR")


def test_load_skill_tool():
    assert load_skill.invoke({"skill": "sqli"}).startswith("# Skill: sqli")
    assert load_skill.invoke({"skill": "../etc/passwd"}).startswith("ERROR")


def test_role_prompt_carries_skill_index():
    web = role_prompt("web", "engagement: demo", "none")
    assert "## Skills" in web
    assert "load_skill" in web and "access-control" in web
    boss = role_prompt("supervisor", "engagement: demo", "none")
    assert "## Skills" not in boss
