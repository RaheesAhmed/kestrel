"""Interactive chat loop."""

from __future__ import annotations

import json
import time
import uuid

from langchain_core.messages import HumanMessage
from langgraph.types import Command
from prompt_toolkit import PromptSession
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from kestrel.cli.renderer import Renderer
from kestrel.config import Settings, get_settings
from kestrel.costs import METER, delta, format_usage
from kestrel.exports import export_json, export_sarif
from kestrel.sessions import load_threads, remember_thread
from kestrel.tools.findings import load_findings
from kestrel.tools.scope import scope_text
from kestrel.trace import Tracer

_PROMPT = [("class:prompt", "kestrel › ")]

_SEVERITY = {
    "critical": "bold red",
    "high": "red",
    "medium": "yellow",
    "low": "cyan",
    "info": "k.muted",
}

_EXIT = {"/exit", "/quit", "exit", "quit"}


def _help(console: Console) -> None:
    table = Table.grid(padding=(0, 3))
    table.add_column(style="k.accent")
    table.add_column(style="white")
    for command, description in (
        ("/scope", "show the engagement scope"),
        ("/findings", "list the findings ledger"),
        ("/report", "print the written report"),
        ("/export", "write findings.json and findings.sarif"),
        ("/usage", "show token and cost totals"),
        ("/threads", "list saved threads"),
        ("/resume <id>", "switch to a saved thread"),
        ("/trace", "show the session trace file"),
        ("/new", "start a fresh thread"),
        ("/clear", "clear the screen"),
        ("/exit", "leave Kestrel"),
    ):
        table.add_row(command, description)
    console.print(
        Panel(table, title="[k.muted]commands[/k.muted]", border_style="k.faint")
    )
    console.print(
        "[k.faint]Anything else is sent to the supervisor, which delegates to "
        "recon, web, analyst or reporter.[/k.faint]"
    )


def _scope(console: Console) -> None:
    console.print(
        Panel(scope_text(), title="[k.muted]scope[/k.muted]", border_style="k.faint")
    )
    console.print(f"[k.faint]{get_settings().scope_path.resolve()}[/k.faint]")


def _findings(console: Console) -> None:
    rows = load_findings()
    if not rows:
        console.print("[k.muted]no findings recorded yet[/k.muted]")
        return
    table = Table(box=None, pad_edge=False, header_style="k.muted")
    for column in ("id", "severity", "title", "target", "status"):
        table.add_column(column)
    for row in rows[-25:]:
        severity = str(row.get("severity", "info"))
        table.add_row(
            row.get("id", ""),
            f"[{_SEVERITY.get(severity, 'white')}]{severity}[/]",
            row.get("title", ""),
            row.get("target", ""),
            row.get("status", ""),
        )
    console.print(table)


def _report(console: Console) -> None:
    path = get_settings().report_path
    if not path.exists():
        console.print("[k.muted]no report yet — ask for one in chat[/k.muted]")
        return
    console.print(Markdown(path.read_text(encoding="utf-8")))
    console.print(f"[k.faint]{path}[/k.faint]")


def _export(console: Console) -> None:
    console.print(f"[white]{export_json()}[/white]")
    console.print(f"[white]{export_sarif()}[/white]")


def _usage(console: Console) -> None:
    totals = METER.totals()
    if not totals.calls:
        console.print("[k.muted]no model calls recorded yet[/k.muted]")
        return
    table = Table(box=None, pad_edge=False, header_style="k.muted")
    for column in ("model", "calls", "input", "output", "cost"):
        table.add_column(column, justify="right" if column != "model" else "left")
    for model, usage in METER.by_model.items():
        table.add_row(
            model,
            str(usage.calls),
            f"{usage.input_tokens:,}",
            f"{usage.output_tokens:,}",
            f"${usage.cost:.4f}",
        )
    table.add_row(
        "[bold]total[/bold]",
        str(totals.calls),
        f"{totals.input_tokens:,}",
        f"{totals.output_tokens:,}",
        f"${totals.cost:.4f}",
    )
    console.print(table)


def _threads(console: Console, index_path, current: str) -> None:
    rows = load_threads(index_path)
    if not rows:
        console.print("[k.muted]no saved threads yet[/k.muted]")
        return
    table = Table(box=None, pad_edge=False, header_style="k.muted")
    for column in ("thread", "title", "created"):
        table.add_column(column)
    for row in rows[-15:]:
        mark = "·" if row.get("id") == current else " "
        table.add_row(
            f"{mark} {row.get('id', '')}",
            row.get("title", ""),
            row.get("created", ""),
        )
    console.print(table)


def _trace(console: Console, tracer: Tracer) -> None:
    console.print(f"[k.faint]{tracer.path}[/k.faint]")
    if not tracer.path.exists():
        console.print("[k.muted]no events yet[/k.muted]")
        return
    lines = tracer.path.read_text(encoding="utf-8").splitlines()[-8:]
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = str(event.get("type", "?"))
        detail = event.get("name") or event.get("next") or event.get("text") or ""
        console.print(
            f"[k.faint]{event.get('ts', '')}[/k.faint] "
            f"[k.muted]{kind}[/k.muted] {str(detail)[:90]}"
        )


def _command(line: str, console: Console) -> None:
    name = line.split()[0]
    if name == "/help":
        _help(console)
    elif name == "/scope":
        _scope(console)
    elif name == "/findings":
        _findings(console)
    elif name == "/report":
        _report(console)
    elif name == "/export":
        _export(console)
    elif name == "/usage":
        _usage(console)
    elif name == "/clear":
        console.clear()
    else:
        console.print(f"[k.muted]unknown command {name} — try /help[/k.muted]")


async def _pending(graph, config) -> list:
    state = await graph.aget_state(config)
    return [item for task in state.tasks for item in task.interrupts]


async def _approve(console: Console, session: PromptSession, value) -> bool:
    calls = value.get("calls") if isinstance(value, dict) else None
    lines = []
    for call in calls or []:
        args = call.get("args") or {}
        method = str(args.get("method", "GET")).upper()
        lines.append(f"{method} {args.get('url', '')}")
    body = "\n".join(lines) or "state-changing request"
    console.print(
        Panel(
            body,
            title="[yellow]approval required[/yellow]",
            border_style="yellow",
        )
    )
    try:
        answer = await session.prompt_async([("class:prompt", "approve? [y/N] ")])
    except (EOFError, KeyboardInterrupt):
        return False
    return answer.strip().lower().startswith("y")


async def chat(
    console: Console, graph, session: PromptSession, settings: Settings
) -> None:
    sessions_dir = settings.home / "sessions"
    index_path = sessions_dir / "index.json"
    thread = uuid.uuid4().hex[:8]
    tracer = Tracer(sessions_dir / f"{thread}.jsonl")
    renderer = Renderer(console, tracer=tracer)
    console.print(f"[k.faint]thread {thread} · /help for commands[/k.faint]")

    while True:
        try:
            line = (await session.prompt_async(_PROMPT)).strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not line:
            continue
        if line in _EXIT:
            break

        if line.startswith("/"):
            name, _, rest = line.partition(" ")
            if name == "/new":
                thread = uuid.uuid4().hex[:8]
                tracer = Tracer(sessions_dir / f"{thread}.jsonl")
                renderer = Renderer(console, tracer=tracer)
                console.print(f"[k.muted]new thread[/k.muted] [white]{thread}[/white]")
                continue
            if name == "/resume":
                target = rest.strip()
                if target:
                    thread = target
                    tracer = Tracer(sessions_dir / f"{thread}.jsonl")
                    renderer = Renderer(console, tracer=tracer)
                    console.print(
                        f"[k.muted]thread[/k.muted] [white]{thread}[/white]"
                    )
                else:
                    console.print("[k.muted]usage: /resume <thread>[/k.muted]")
                continue
            if name == "/threads":
                _threads(console, index_path, thread)
                continue
            if name == "/trace":
                _trace(console, tracer)
                continue
            _command(line, console)
            continue

        remember_thread(index_path, thread, line[:70])
        tracer.write({"type": "user", "text": line})
        payload = {"messages": [HumanMessage(content=line)]}
        config = {"configurable": {"thread_id": thread}, "recursion_limit": 80}
        before = METER.totals()
        started = time.monotonic()
        try:
            while True:
                await renderer.run(graph, payload, config)
                pending = await _pending(graph, config)
                if not pending:
                    break
                approved = await _approve(console, session, pending[0].value)
                tracer.write(
                    {
                        "type": "approval",
                        "approved": approved,
                        "value": pending[0].value,
                    }
                )
                payload = Command(resume=approved)
        except KeyboardInterrupt:
            console.print("[yellow]interrupted[/yellow]")

        used = delta(before, METER.totals())
        if used.calls:
            elapsed = time.monotonic() - started
            console.print(f"[k.faint]{format_usage(used, elapsed)}[/k.faint]")
            tracer.write(
                {
                    "type": "usage",
                    "input": used.input_tokens,
                    "output": used.output_tokens,
                    "cost": round(used.cost, 6),
                    "seconds": round(elapsed, 1),
                }
            )

    console.print("[k.muted]bye[/k.muted]")
