"""Tool execution node with concurrency and an approval gate."""

from __future__ import annotations

import asyncio

from langchain_core.messages import ToolMessage
from langgraph.types import interrupt

from kestrel.streaming import emit
from kestrel.tools.scope import load_scope

REQUEST_TOOLS = {"http_request", "session_request"}


def requires_approval(call: dict, confirm_methods: list[str]) -> bool:
    if call["name"] not in REQUEST_TOOLS:
        return False
    method = str((call.get("args") or {}).get("method", "GET")).upper()
    return method in {item.upper() for item in confirm_methods}


async def _invoke(tool, args: dict) -> str:
    if tool is None:
        return "ERROR: unknown tool"
    try:
        return str(await tool.ainvoke(args))
    except Exception as exc:  # noqa: BLE001 - surfaced to the agent
        return f"ERROR: {type(exc).__name__}: {exc}"


def make_tools_node(role: str, tools: list):
    registry = {item.name: item for item in tools}

    async def run_tools(state: dict) -> dict:
        message = state["messages"][-1]
        calls = message.tool_calls
        confirm = load_scope().confirm_methods
        gated = [call for call in calls if requires_approval(call, confirm)]

        approved = True
        if gated:
            approved = bool(
                interrupt(
                    {
                        "kind": "approval",
                        "calls": [
                            {"name": call["name"], "args": call.get("args") or {}}
                            for call in gated
                        ],
                    }
                )
            )

        results: dict[str, str] = {}
        pending: list[dict] = []
        for call in calls:
            if requires_approval(call, confirm) and not approved:
                results[call["id"]] = (
                    "DENIED: state-changing request rejected by the operator."
                )
                continue
            emit(
                {
                    "type": "tool_call",
                    "role": role,
                    "name": call["name"],
                    "args": call.get("args") or {},
                }
            )
            pending.append(call)

        gathered = await asyncio.gather(
            *(
                _invoke(registry.get(call["name"]), call.get("args") or {})
                for call in pending
            )
        )
        for call, text in zip(pending, gathered, strict=True):
            emit(
                {
                    "type": "tool_result",
                    "role": role,
                    "name": call["name"],
                    "result": text,
                }
            )
            results[call["id"]] = text

        outputs = [
            ToolMessage(
                content=results[call["id"]],
                tool_call_id=call["id"],
                name=call["name"],
            )
            for call in calls
        ]
        return {"messages": outputs}

    return run_tools
