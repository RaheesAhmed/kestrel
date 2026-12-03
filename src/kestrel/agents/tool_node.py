"""Tool execution node with an approval gate for state-changing requests."""

from __future__ import annotations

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

        outputs = []
        for call in calls:
            name = call["name"]
            args = call.get("args") or {}
            denied = requires_approval(call, confirm) and not approved
            if denied:
                text = "DENIED: state-changing request rejected by the operator."
            else:
                emit({"type": "tool_call", "role": role, "name": name, "args": args})
                tool = registry.get(name)
                if tool is None:
                    text = f"ERROR: unknown tool '{name}'"
                else:
                    try:
                        text = str(await tool.ainvoke(args))
                    except Exception as exc:  # noqa: BLE001
                        text = f"ERROR: {type(exc).__name__}: {exc}"
            emit({"type": "tool_result", "role": role, "name": name, "result": text})
            outputs.append(
                ToolMessage(content=text, tool_call_id=call["id"], name=name)
            )
        return {"messages": outputs}

    return run_tools
