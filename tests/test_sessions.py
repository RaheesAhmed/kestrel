"""Session helpers."""

import json

from kestrel.sessions import load_threads, remember_thread
from kestrel.trace import Tracer


def test_tracer_appends_jsonl(tmp_path):
    tracer = Tracer(tmp_path / "sessions" / "abc.jsonl")
    tracer.write({"type": "route", "next": "recon"})
    tracer.write({"type": "tool_call", "name": "dns_lookup"})

    lines = tracer.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    first = json.loads(lines[0])
    assert first["type"] == "route"
    assert "ts" in first


def test_remember_thread_dedupes(tmp_path):
    path = tmp_path / "index.json"
    remember_thread(path, "abc", "scan the lab")
    remember_thread(path, "abc", "scan the lab again")
    remember_thread(path, "def", "enumerate hosts")

    rows = load_threads(path)
    assert [row["id"] for row in rows] == ["abc", "def"]
    assert rows[0]["title"] == "scan the lab again"
