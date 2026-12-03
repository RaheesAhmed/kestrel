"""Approval gate for state-changing requests."""

import pytest
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from kestrel import config
from kestrel.agents.tool_node import make_tools_node, requires_approval
from kestrel.state import AgentState
from kestrel.tools import scope as scope_mod


@pytest.fixture
def lab(tmp_path, monkeypatch):
    path = tmp_path / "scope.yaml"
    path.write_text(
        "engagement: test\n"
        "allowed_hosts: [127.0.0.1]\n"
        "methods: [GET, POST]\n"
        "allow_private: true\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KESTREL_SCOPE_PATH", str(path))
    config.get_settings.cache_clear()
    scope_mod.reset_counters()
    yield
    config.get_settings.cache_clear()


def build(seen: list):
    @tool("http_request")
    def fake_request(url: str, method: str = "GET") -> str:
        """Fake outbound request."""
        seen.append(method)
        return f"called {method} {url}"

    builder = StateGraph(AgentState)
    builder.add_node("tools", make_tools_node("web", [fake_request]))
    builder.add_edge(START, "tools")
    builder.add_edge("tools", END)
    return builder.compile(checkpointer=InMemorySaver())


def request(method: str) -> dict:
    call = {"name": "http_request", "args": {"url": "http://127.0.0.1/"}, "id": "c1"}
    call["args"]["method"] = method
    return {"messages": [AIMessage(content="", tool_calls=[call])]}


def test_requires_approval_only_for_gated_methods():
    confirm = ["POST", "DELETE"]
    post = {"name": "http_request", "args": {"method": "post"}}
    get = {"name": "http_request", "args": {"method": "GET"}}
    dns = {"name": "dns_lookup", "args": {"method": "POST"}}
    session = {"name": "session_request", "args": {"method": "DELETE"}}
    assert requires_approval(post, confirm)
    assert not requires_approval(get, confirm)
    assert not requires_approval(dns, confirm)
    assert requires_approval(session, confirm)


async def test_post_waits_for_approval(lab):
    seen: list = []
    graph = build(seen)
    config_ = {"configurable": {"thread_id": "t1"}}
    await graph.ainvoke(request("POST"), config_)

    state = await graph.aget_state(config_)
    assert any(task.interrupts for task in state.tasks)
    assert seen == []

    await graph.ainvoke(Command(resume=True), config_)
    assert seen == ["POST"]
    final = (await graph.aget_state(config_)).values["messages"][-1]
    assert "called POST" in final.content


async def test_rejection_skips_request(lab):
    seen: list = []
    graph = build(seen)
    config_ = {"configurable": {"thread_id": "t2"}}
    await graph.ainvoke(request("POST"), config_)
    await graph.ainvoke(Command(resume=False), config_)

    assert seen == []
    final = (await graph.aget_state(config_)).values["messages"][-1]
    assert final.content.startswith("DENIED")


async def test_get_does_not_interrupt(lab):
    seen: list = []
    graph = build(seen)
    config_ = {"configurable": {"thread_id": "t3"}}
    await graph.ainvoke(request("GET"), config_)

    state = await graph.aget_state(config_)
    assert not any(task.interrupts for task in state.tasks)
    assert seen == ["GET"]
