"""Compiled multi-agent graph."""

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from kestrel.agents.supervisor import build_supervisor
from kestrel.agents.worker import build_worker
from kestrel.state import AgentState
from kestrel.tools import ROLES
from kestrel.tools.findings import digest
from kestrel.tools.scope import scope_text


def _route(state: AgentState) -> str:
    target = state.get("next", "finish")
    return target if target in ROLES else "finish"


def build_graph(checkpointer=None):
    scope = scope_text()
    ledger = digest()

    builder = StateGraph(AgentState)
    builder.add_node("supervisor", build_supervisor(scope, ledger))
    for role in ROLES:
        builder.add_node(role, build_worker(role, scope, ledger))

    builder.add_edge(START, "supervisor")
    builder.add_conditional_edges(
        "supervisor", _route, {**{role: role for role in ROLES}, "finish": END}
    )
    for role in ROLES:
        builder.add_edge(role, "supervisor")

    return builder.compile(
        checkpointer=checkpointer or InMemorySaver(), name="kestrel"
    )
