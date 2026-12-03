"""Supervisor routing node."""

from __future__ import annotations

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from kestrel.config import get_settings
from kestrel.context.summarize import prepare, summary_block
from kestrel.memory import brief
from kestrel.models import build_fallback, build_model
from kestrel.prompts.loader import role_prompt
from kestrel.state import AgentState
from kestrel.streaming import emit
from kestrel.text import text_of

_ALIASES = {
    "recon": "recon",
    "reconnaissance": "recon",
    "web": "web",
    "webapp": "web",
    "web_app": "web",
    "analyst": "analyst",
    "analysis": "analyst",
    "reporter": "reporter",
    "report": "reporter",
    "finish": "finish",
    "done": "finish",
    "stop": "finish",
}


def parse_route(raw: str) -> dict | None:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    target = _ALIASES.get(str(data.get("next", "")).strip().lower())
    if target is None:
        return None
    return {
        "next": target,
        "instruction": str(data.get("instruction", "")).strip(),
        "reason": str(data.get("reason", "")).strip(),
    }


async def _decide(model, prompt: str, messages: list) -> dict | None:
    base = [SystemMessage(prompt), *messages]
    response = await model.ainvoke(base)
    route = parse_route(text_of(response.content))
    if route:
        return route
    retry = await model.ainvoke(
        [
            *base,
            response,
            HumanMessage(content="Return only the JSON routing object."),
        ]
    )
    return parse_route(text_of(retry.content))


def _turn_start(messages: list) -> bool:
    if not messages:
        return False
    last = messages[-1]
    if not isinstance(last, HumanMessage):
        return False
    return not str(last.content).startswith("Task from supervisor:")


def build_supervisor(scope: str, digest: str):
    settings = get_settings()
    model = build_model("fast", temperature=0, max_tokens=600)
    fallback = build_fallback("fast", temperature=0, max_tokens=600)
    chain = model.with_fallbacks([fallback]) if fallback else model
    summary_model = build_model(
        "fast",
        temperature=0,
        max_tokens=settings.summary_tokens,
        streaming=False,
    )
    prompt = role_prompt("supervisor", scope, digest)

    async def supervisor(state: AgentState) -> dict:
        raw = state.get("messages", [])
        step = 1 if _turn_start(raw) else state.get("step", 0) + 1
        if step > settings.max_steps:
            emit({"type": "route", "next": "finish", "note": "Step budget exhausted."})
            return {"next": "finish", "step": step, "note": "Step budget exhausted."}

        messages, summary = await prepare(
            raw, settings.context_budget, state.get("summary", ""), summary_model
        )
        fresh = not state.get("brief_sent")
        memory = brief() if fresh else ""
        if memory:
            emit({"type": "memory", "injected": True, "chars": len(memory)})
        prompt_text = prompt + summary_block(summary)
        if memory:
            prompt_text += f"\n\n{memory}"
        route = await _decide(chain, prompt_text, messages)
        flag = {"brief_sent": True} if fresh else {}
        if route is None:
            emit({"type": "route", "next": "finish", "note": "No valid route returned."})
            return {
                "next": "finish",
                "step": step,
                "note": "No valid route returned.",
                "summary": summary,
                **flag,
            }
        if route["next"] == "finish":
            note = route["reason"] or "Done."
            emit({"type": "route", "next": "finish", "note": note})
            return {
                "next": "finish",
                "step": step,
                "note": note,
                "summary": summary,
                **flag,
            }

        task_text = (
            f"Task from supervisor: {route['instruction'] or route['reason']}"
        )
        if memory:
            task_text += f"\n\nEngagement memory:\n{memory}"
        task = HumanMessage(content=task_text)
        emit(
            {
                "type": "route",
                "next": route["next"],
                "note": route["reason"],
                "task": route["instruction"],
            }
        )
        return {
            "next": route["next"],
            "step": step,
            "note": route["reason"],
            "summary": summary,
            "messages": [task],
            **flag,
        }

    return supervisor
