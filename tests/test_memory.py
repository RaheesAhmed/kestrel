"""Engagement memory storage, capture and brief."""

import importlib
import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import kestrel.tools.findings as findings_mod
import kestrel.tools.scope as scope_mod
from kestrel.memory import capture, store

brief_mod = importlib.import_module("kestrel.memory.brief")

NAME = "local-lab"


def allow_all(monkeypatch):
    monkeypatch.setattr(scope_mod, "host_in_scope", lambda host: True)


def no_findings(monkeypatch):
    monkeypatch.setattr(findings_mod, "load_findings", lambda: [])


def test_slug_is_filesystem_safe():
    assert store.slug("Local Lab / rehan.ai") == "local-lab-rehan.ai"
    assert store.slug("!!!") == "default"


def test_assets_roundtrip_and_dedupe(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    ok, _ = store.add_asset("rehan.ai", "tech", "LiteSpeed", NAME, tmp_path)
    assert ok
    again, message = store.add_asset("rehan.ai", "tech", "litespeed", NAME, tmp_path)
    assert not again and "already" in message
    data = store.load(NAME, tmp_path)
    assert data["hosts"]["rehan.ai"]["tech"] == ["LiteSpeed"]
    assert (tmp_path / f"{NAME}.json").exists()


def test_asset_rejects_unknown_kind_and_host(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    ok, message = store.add_asset("rehan.ai", "bogus", "x", NAME, tmp_path)
    assert not ok and "kind" in message
    monkeypatch.setattr(scope_mod, "host_in_scope", lambda host: False)
    ok, message = store.add_asset("evil.test", "tech", "x", NAME, tmp_path)
    assert not ok and "DENIED" in message


def test_lessons_dedupe_and_cap(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    for index in range(55):
        store.add_lesson("failed_attempt", f"attempt {index}", "rehan.ai", NAME, tmp_path)
    duplicate, message = store.add_lesson(
        "failed_attempt", "attempt 54", "rehan.ai", NAME, tmp_path
    )
    assert not duplicate and "already" in message
    data = store.load(NAME, tmp_path)
    assert len(data["lessons"]) == store.MAX_LESSONS
    assert data["lessons"][-1]["text"] == "attempt 54"


def test_lesson_rejects_bad_category(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    ok, message = store.add_lesson("hunch", "x", "", NAME, tmp_path)
    assert not ok and "category" in message


def test_capture_extracts_request_activity_and_findings():
    messages = [
        HumanMessage(content="get the header of rehan.ai"),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "http_request",
                    "args": {"method": "HEAD", "url": "https://rehan.ai"},
                    "id": "c1",
                }
            ],
        ),
        ToolMessage(content="HTTP/1.1 200 OK\nserver: LiteSpeed", tool_call_id="c1"),
        AIMessage(
            content="",
            tool_calls=[
                {"name": "save_finding", "args": {"title": "x"}, "id": "c2"}
            ],
        ),
        ToolMessage(content="saved 0123456789ab: [low] x", tool_call_id="c2"),
        AIMessage(content="done"),
    ]
    row = capture.episode(messages, "thread1", "Headers delivered.")
    assert row["request"] == "get the header of rehan.ai"
    assert "http_request https://rehan.ai" in row["activity"]
    assert "HTTP/1.1 200 OK" in row["activity"]
    assert row["findings"] == ["0123456789ab"]
    assert row["outcome"] == "Headers delivered."


def test_capture_ignores_supervisor_tasks():
    messages = [
        HumanMessage(content="map rehan.ai"),
        HumanMessage(content="Task from supervisor: run recon"),
        AIMessage(content="done"),
    ]
    row = capture.episode(messages, "t", "")
    assert row["request"] == "map rehan.ai"


def test_brief_contains_state_and_caps(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    no_findings(monkeypatch)
    store.add_asset("rehan.ai", "tech", "LiteSpeed", NAME, tmp_path)
    store.add_lesson(
        "blocked", "POST /login needs CSRF token", "rehan.ai", NAME, tmp_path
    )
    for index in range(6):
        store.add_episode(
            {
                "thread": f"t{index}",
                "request": f"request {index}",
                "activity": [f"HEAD / {index}"],
                "outcome": f"outcome {index}",
            },
            NAME,
            tmp_path,
        )
    text = brief_mod.brief(NAME, tmp_path)
    assert "LiteSpeed" in text
    assert "CSRF" in text
    assert "request 5" in text
    tight = brief_mod.brief(NAME, tmp_path, limit_tokens=40)
    assert len(tight) < len(text)
    assert "recall_memory" in tight


def test_brief_empty_returns_nothing(tmp_path, monkeypatch):
    no_findings(monkeypatch)
    assert brief_mod.brief(NAME, tmp_path) == ""


def test_corrupt_file_is_quarantined(tmp_path, monkeypatch):
    path = store.memory_path(NAME, tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    data = store.load(NAME, tmp_path)
    assert data["hosts"] == {}
    assert path.with_suffix(".bad").exists()


def test_redaction_applies_to_lessons(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    store.add_lesson("constraint", "cookie: session=abc123", "rehan.ai", NAME, tmp_path)
    data = store.load(NAME, tmp_path)
    assert "abc123" not in json.dumps(data)


def test_detail_sections(tmp_path, monkeypatch):
    allow_all(monkeypatch)
    no_findings(monkeypatch)
    store.add_asset("rehan.ai", "auth", "cookie session", NAME, tmp_path)
    text = brief_mod.detail("assets", NAME, tmp_path)
    assert "cookie session" in text


def test_finish_node_records_episode(monkeypatch):
    import kestrel.graph as graph_mod

    seen = {}

    def fake_record(messages, thread, note):
        seen.update(thread=thread, note=note, messages=messages)
        return {"request": "", "findings": []}

    monkeypatch.setattr(graph_mod, "record", fake_record)
    graph_mod._remember(
        {"messages": [], "note": "done"}, {"configurable": {"thread_id": "abc"}}
    )
    assert seen == {"thread": "abc", "note": "done", "messages": []}


def test_memory_node_runs_inside_a_graph(monkeypatch):
    from langchain_core.messages import HumanMessage
    from langgraph.graph import END, START, StateGraph

    import kestrel.graph as graph_mod
    from kestrel.state import AgentState

    seen = {}

    def fake_record(messages, thread, note):
        seen.update(thread=thread, note=note)
        return {"request": "", "findings": []}

    monkeypatch.setattr(graph_mod, "record", fake_record)
    builder = StateGraph(AgentState)
    builder.add_node("memory", graph_mod._remember)
    builder.add_edge(START, "memory")
    builder.add_edge("memory", END)
    graph = builder.compile()
    graph.invoke(
        {"messages": [HumanMessage(content="hi")], "note": "done"},
        {"configurable": {"thread_id": "graph-thread"}},
    )
    assert seen == {"thread": "graph-thread", "note": "done"}


def test_roles_expose_memory_tools():
    from kestrel.tools import tools_for

    web = {item.name for item in tools_for("web")}
    assert {"recall_memory", "remember_asset", "remember_lesson"} <= web
    reporter = {item.name for item in tools_for("reporter")}
    assert "recall_memory" in reporter
    assert "remember_asset" not in reporter

