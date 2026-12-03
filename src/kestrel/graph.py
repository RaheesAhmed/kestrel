"""Compiled multi-agent graph."""

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from kestrel.agents.supervisor import build_supervisor
from kestrel.agents.worker import build_worker
from kestrel.memory import record
from kestrel.state import AgentState
from kestrel.streaming import emit
from kestrel.tools import ROLES
from kestrel.tools.findings import digest
from kestrel.tools.scope import scope_text


def _route(state: AgentState) -> str:
    target = state.get("next", "finish")
    return target if target in ROLES else "finish"


def _remember(state: AgentState, config: RunnableConfig) -> dict:
    thread = str((config or {}).get("configurable", {}).get("thread_id") or "")
    try:
        row = record(state.get("messages", []), thread, state.get("note", ""))
    except OSError as exc:
        emit({"type": "memory", "error": str(exc)})
        return {}
    emit(
        {
            "type": "memory",
            "recorded": True,
            "request": str(row.get("request") or "")[:120],
            "findings": row.get("findings") or [],
        }
    )
    return {}


def build_graph(checkpointer=None):
    scope = scope_text()
    ledger = digest()

    builder = StateGraph(AgentState)
    builder.add_node("supervisor", build_supervisor(scope, ledger))
    for role in ROLES:
        builder.add_node(role, build_worker(role, scope, ledger))
    builder.add_node("memory", _remember)

    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges(
        "supervisor",
        _route,
        {**{role: role for role in ROLES}, "finish": "memory"},
    )
    for role in ROLES:
        builder.add_edge(role, "supervisor")
    builder.add_edge("memory", END)

    return builder.compile(
        checkpointer=checkpointer or InMemorySaver(), name="kestrel"
    )
