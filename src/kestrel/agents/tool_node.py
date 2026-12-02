"""Tool execution node that reports every call and result to the stream."""

from __future__ import annotations

from langchain_core.messages import ToolMessage

from kestrel.streaming import emit


def make_tools_node(role: str, tools: list):
    registry = {item.name: item for item in tools}

    async def run_tools(state: dict) -> dict:
        message = state["messages"][-1]
        outputs = []
        for call in message.tool_calls:
            name = call["name"]
            args = call.get("args") or {}
            emit({"type": "tool_call", "role": role, "name": name, "args": args})

            tool = registry.get(name)
            if tool is None:
                result = f"ERROR: unknown tool '{name}'"
            else:
                try:
                    result = await tool.ainvoke(args)
                except Exception as exc:  # noqa: BLE001
                    result = f"ERROR: {type(exc).__name__}: {exc}"

            text = str(result)
            emit({"type": "tool_result", "role": role, "name": name, "result": text})
            outputs.append(
                ToolMessage(content=text, tool_call_id=call["id"], name=name)
            )
        return {"messages": outputs}

    return run_tools
