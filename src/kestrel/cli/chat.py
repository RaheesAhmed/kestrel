"""Interactive chat loop."""

from __future__ import annotations

import uuid

from langchain_core.messages import HumanMessage
from prompt_toolkit import PromptSession
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from kestrel.cli.renderer import Renderer
from kestrel.config import get_settings
from kestrel.tools.findings import load_findings
from kestrel.tools.scope import scope_text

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
        ("/new", "start a fresh conversation thread"),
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
    settings = get_settings()
    console.print(
        Panel(scope_text(), title="[k.muted]scope[/k.muted]", border_style="k.faint")
    )
    console.print(f"[k.faint]{settings.scope_path.resolve()}[/k.faint]")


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
    elif name == "/clear":
        console.clear()
    else:
        console.print(f"[k.muted]unknown command {name} — try /help[/k.muted]")


async def chat(console: Console, graph, session: PromptSession) -> None:
    thread = uuid.uuid4().hex[:8]
    renderer = Renderer(console)
    console.print(
        f"[k.faint]thread {thread} · /help for commands[/k.faint]"
    )

    while True:
        try:
            line = (await session.prompt_async(_PROMPT)).strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not line:
            continue
        if line in _EXIT:
            break
        if line == "/new":
            thread = uuid.uuid4().hex[:8]
            renderer = Renderer(console)
            console.print(f"[k.muted]new thread[/k.muted] [white]{thread}[/white]")
            continue
        if line.startswith("/"):
            _command(line, console)
            continue

        payload = {"messages": [HumanMessage(content=line)]}
        config = {"configurable": {"thread_id": thread}, "recursion_limit": 80}
        try:
            await renderer.run(graph, payload, config)
        except KeyboardInterrupt:
            console.print("[yellow]interrupted[/yellow]")

    console.print("[k.muted]bye[/k.muted]")
