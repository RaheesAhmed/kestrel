"""Subagent graph factory."""

from __future__ import annotations

from langchain_core.messages import SystemMessage
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import tools_condition

from kestrel.agents.tool_node import make_tools_node
from kestrel.config import get_settings
from kestrel.context.compaction import compact
from kestrel.models import build_model
from kestrel.prompts.loader import role_prompt
from kestrel.state import AgentState
from kestrel.tools import tools_for


def build_worker(role: str, scope: str, digest: str):
    tools = tools_for(role)
    model = build_model().bind_tools(tools)
    prompt = role_prompt(role, scope, digest)
    budget = get_settings().context_budget

    async def agent(state: AgentState) -> dict:
        messages = compact(state.get("messages", []), budget)
        response = await model.ainvoke([SystemMessage(prompt), *messages])
        return {"messages": [response]}

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent)
    builder.add_node("tools", make_tools_node(role, tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile(name=role)
