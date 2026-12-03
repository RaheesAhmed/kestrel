"""Stream renderer for graph execution."""

from __future__ import annotations

import json

from langchain_core.messages import AIMessageChunk
from rich.console import Console
from rich.text import Text

from kestrel.text import text_of
from kestrel.trace import Tracer

_ROLE_STYLES = {
    "recon": "k.recon",
    "web": "k.web",
    "analyst": "k.analyst",
    "reporter": "k.reporter",
}


def _role_of(metadata: dict) -> str:
    namespace = str(metadata.get("langgraph_checkpoint_ns") or "")
    root = namespace.split(":")[0].split("|")[-1]
    return root or str(metadata.get("langgraph_node") or "agent")


class Renderer:
    def __init__(
        self,
        console: Console,
        verbose: bool = False,
        tracer: Tracer | None = None,
    ) -> None:
        self.console = console
        self.verbose = verbose
        self.tracer = tracer
        self.status = console.status(
            "[k.muted]supervisor · deciding…[/k.muted]", spinner="dots12"
        )
        self.live = False
        self.role: str | None = None
        self.message_id: str | None = None
        self.streaming = False
        self.buffer = ""

    async def run(self, graph, payload: dict, config: dict) -> None:
        self._resume("supervisor · deciding…")
        try:
            stream = graph.astream(
                payload,
                config,
                stream_mode=["messages", "custom"],
                subgraphs=True,
            )
            async for item in stream:
                _, mode, data = item if len(item) == 3 else (None, *item)
                if mode == "custom":
                    self._event(data)
                else:
                    self._message(data)
        finally:
            self._end_text()
            self._pause()
            self.console.print()

    def _trace(self, event: dict) -> None:
        if self.tracer is not None:
            self.tracer.write(event)

    def _resume(self, label: str) -> None:
        self.status.update(f"[k.muted]{label}[/k.muted]")
        if not self.live:
            self.status.start()
            self.live = True

    def _pause(self) -> None:
        if self.live:
            self.status.stop()
            self.live = False

    def _end_text(self) -> None:
        if not self.streaming:
            return
        self.console.print()
        self.streaming = False
        if self.buffer:
            self._trace({"type": "message", "role": self.role, "text": self.buffer})
            self.buffer = ""

    def _message(self, data) -> None:
        chunk, metadata = data
        if not isinstance(chunk, AIMessageChunk):
            return
        text = text_of(chunk.content)
        if not text:
            return

        role = _role_of(metadata)
        if role == "supervisor":
            return
        message_id = chunk.id or role
        if role != self.role or message_id != self.message_id:
            self._end_text()
            self._pause()
            self.role = role
            self.message_id = message_id
            style = _ROLE_STYLES.get(role, "k.accent")
            self.console.print()
            self.console.print(
                f"[{style}]▌ {role}[/{style}] [k.faint]· response[/k.faint]"
            )
            self.streaming = True
        self.buffer += text
        self.console.print(text, end="", markup=False, highlight=False, soft_wrap=True)

    def _event(self, event: dict) -> None:
        self._trace(event)
        kind = event.get("type")
        role = str(event.get("role") or "")
        style = _ROLE_STYLES.get(role, "k.accent")

        if kind == "route":
            self._end_text()
            self._pause()
            target = event.get("next")
            note = str(event.get("note") or "")
            if target == "finish":
                self.console.print(
                    f"[k.muted]◆ supervisor[/k.muted] [k.faint]{note}[/k.faint]"
                )
                return
            self.console.print(
                f"[k.muted]◆ supervisor →[/k.muted] [{style}]{target}[/{style}] "
                f"[k.faint]{note}[/k.faint]"
            )
            self._resume(f"{target} · working…")
            return

        if kind == "tool_call":
            self._end_text()
            self._pause()
            args = json.dumps(event.get("args") or {}, ensure_ascii=False)
            if len(args) > 140:
                args = args[:137] + "…"
            self.console.print(
                f"  [{style}]⚙ {event.get('name')}[/{style}] [k.faint]{args}[/k.faint]"
            )
            self._resume(f"{role} · running {event.get('name')}…")
            return

        if kind == "tool_result":
            self._pause()
            name = event.get("name")
            self.console.print(self._result(name, str(event.get("result") or "")))
            self._resume(f"{role} · thinking…")

    def _result(self, tool: str, result: str) -> Text:
        lines = result.strip().splitlines() or [""]
        limit = len(lines) if self.verbose else min(len(lines), 3)
        body = Text()
        for index, line in enumerate(lines[:limit]):
            if index == 0:
                body.append(f"  ✔ {tool}: ", style="green")
            else:
                body.append("    ", style="")
            clipped = line[:160] + ("…" if len(line) > 160 else "")
            body.append(clipped + "\n", style="k.muted")
        if len(lines) > limit:
            body.append(f"    … {len(lines) - limit} more lines\n", style="k.faint")
        return body
