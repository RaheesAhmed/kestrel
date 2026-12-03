"""Stream renderer for graph execution."""

from __future__ import annotations

import json
import time

from langchain_core.messages import AIMessageChunk
from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.text import Text

from kestrel.costs import METER, model_label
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


def _reasoning(chunk: AIMessageChunk) -> str:
    for key in ("reasoning_content", "reasoning"):
        value = chunk.additional_kwargs.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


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
        self.phase: str | None = None
        self.streaming = False
        self.buffer = ""
        self.view: Live | None = None
        self.rendered_at = 0.0
        self.usage_seen: dict[str, tuple[int, int]] = {}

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
        self.streaming = False
        if self.view is not None:
            self.view.stop()
            self.view = None
            self.console.print(Markdown(self.buffer))
        else:
            self.console.print()
        if self.buffer:
            kind = "thinking" if self.phase == "thinking" else "message"
            self._trace({"type": kind, "role": self.role, "text": self.buffer})
            self.buffer = ""
        self.phase = None

    def _begin(self, role: str, phase: str) -> None:
        self._end_text()
        self._pause()
        self.phase = phase
        style = _ROLE_STYLES.get(role, "k.accent")
        self.console.print()
        self.console.print(f"[{style}]▌ {role}[/{style}] [k.faint]· {phase}[/k.faint]")
        self.streaming = True
        if phase == "response":
            self.view = Live(
                Markdown(""),
                console=self.console,
                refresh_per_second=20,
                transient=True,
                vertical_overflow="visible",
            )
            self.view.start()

    def _paint(self) -> None:
        if self.view is None:
            return
        now = time.monotonic()
        if now - self.rendered_at < 0.1:
            return
        self.rendered_at = now
        self.view.update(Markdown(self.buffer))

    def _usage(self, chunk: AIMessageChunk, role: str) -> None:
        usage = getattr(chunk, "usage_metadata", None)
        if not usage:
            return
        key = chunk.id or role
        input_tokens = int(usage.get("input_tokens") or 0)
        output_tokens = int(usage.get("output_tokens") or 0)
        prev_in, prev_out = self.usage_seen.get(key, (0, 0))
        if input_tokens > prev_in or output_tokens > prev_out:
            label = model_label("fast" if role == "supervisor" else "primary")
            METER.record(
                label,
                max(0, input_tokens - prev_in),
                max(0, output_tokens - prev_out),
            )
            self.usage_seen[key] = (
                max(prev_in, input_tokens),
                max(prev_out, output_tokens),
            )

    def _message(self, data) -> None:
        chunk, metadata = data
        if not isinstance(chunk, AIMessageChunk):
            return
        role = _role_of(metadata)
        self._usage(chunk, role)
        if role == "supervisor":
            return

        reasoning = _reasoning(chunk)
        text = text_of(chunk.content)
        if not reasoning and not text:
            return

        message_id = chunk.id or role
        if role != self.role or message_id != self.message_id:
            self._end_text()
            self._pause()
            self.role = role
            self.message_id = message_id

        if reasoning:
            if self.phase != "thinking":
                self._begin(role, "thinking")
            self.buffer += reasoning
            self.console.print(
                reasoning, end="", style="k.faint", markup=False, highlight=False
            )
        if text:
            if self.phase != "response":
                self._begin(role, "response")
            self.buffer += text
            if self.view is not None:
                self._paint()
            else:
                self.console.print(
                    text, end="", markup=False, highlight=False, soft_wrap=True
                )

    def _event(self, event: dict) -> None:
        self._trace(event)
        kind = event.get("type")
        role = str(event.get("role") or "")
        style = _ROLE_STYLES.get(role, "k.accent")

        if kind == "route":
            self._end_text()
            self._pause()
            target = event.get("next")
            note = str(event.get("note") or "").strip()
            if target == "finish":
                if "\n" in note or len(note) > 160:
                    note = "finished"
                self.console.print(
                    f"[k.muted]◆ supervisor[/k.muted] "
                    f"[k.faint]{note or 'finished'}[/k.faint]"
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
