"""Subagent graph factory."""

from __future__ import annotations

from langchain_core.messages import SystemMessage
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import tools_condition

from kestrel.agents.tool_node import make_tools_node
from kestrel.config import get_settings
from kestrel.context.summarize import prepare, summary_block
from kestrel.models import build_fallback, build_model
from kestrel.prompts.loader import role_prompt
from kestrel.state import AgentState
from kestrel.tools import tools_for


def build_worker(role: str, scope: str, digest: str):
    settings = get_settings()
    tools = tools_for(role)
    primary = build_model().bind_tools(tools)
    fallback = build_fallback()
    chain = primary.with_fallbacks([fallback.bind_tools(tools)]) if fallback else primary
    prompt = role_prompt(role, scope, digest)
    summary_model = build_model(
        "fast",
        temperature=0,
        max_tokens=settings.summary_tokens,
        streaming=False,
    )

    async def agent(state: AgentState) -> dict:
        messages, summary = await prepare(
            state.get("messages", []),
            settings.context_budget,
            state.get("summary", ""),
            summary_model,
        )
        response = await chain.ainvoke(
            [SystemMessage(prompt + summary_block(summary)), *messages]
        )
        return {"messages": [response], "summary": summary}

    builder = StateGraph(AgentState)
    builder.add_node("agent", agent)
    builder.add_node("tools", make_tools_node(role, tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")
    return builder.compile(name=role)
