"""Kestrel command line."""

from __future__ import annotations

import asyncio

import typer
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from kestrel.cli.banner import show_banner
from kestrel.cli.chat import chat
from kestrel.cli.prompt import make_session
from kestrel.cli.theme import make_console
from kestrel.config import get_settings
from kestrel.graph import build_graph
from kestrel.tools.findings import load_findings
from kestrel.tools.scope import scope_text

app = typer.Typer(
    add_completion=False,
    no_args_is_help=False,
    help="Authorized web security assessment agent.",
)

_SEVERITY = {
    "critical": "bold red",
    "high": "red",
    "medium": "yellow",
    "low": "cyan",
    "info": "grey58",
}


def _require_key(console) -> bool:
    if get_settings().openrouter_api_key:
        return True
    console.print(
        Panel(
            "Set OPENROUTER_API_KEY in .env, then rerun.",
            title="[red]missing key[/red]",
            border_style="red",
        )
    )
    return False


def _session() -> None:
    console = make_console()
    settings = get_settings()
    show_banner(console, settings)
    if not _require_key(console):
        raise typer.Exit(1)
    settings.ensure_dirs()
    graph = build_graph()
    try:
        asyncio.run(chat(console, graph, make_session(settings.home / "history")))
    except KeyboardInterrupt:
        console.print("[grey58]bye[/grey58]")


@app.callback(invoke_without_command=True)
def root(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        _session()


@app.command("chat")
def chat_command() -> None:
    """Start the interactive session."""
    _session()


@app.command("scope")
def scope_command() -> None:
    """Show the engagement scope."""
    console = make_console()
    console.print(Panel(scope_text(), title="scope", border_style="grey35"))
    console.print(f"[grey58]{get_settings().scope_path.resolve()}[/grey58]")


@app.command("findings")
def findings_command() -> None:
    """List the findings ledger."""
    console = make_console()
    rows = load_findings()
    if not rows:
        console.print("[grey58]no findings recorded yet[/grey58]")
        return
    table = Table(header_style="grey58")
    for column in ("id", "severity", "title", "target", "status"):
        table.add_column(column)
    for row in rows:
        severity = str(row.get("severity", "info"))
        table.add_row(
            row.get("id", ""),
            f"[{_SEVERITY.get(severity, 'white')}]{severity}[/]",
            row.get("title", ""),
            row.get("target", ""),
            row.get("status", ""),
        )
    console.print(table)


@app.command("report")
def report_command() -> None:
    """Print the written report."""
    console = make_console()
    path = get_settings().report_path
    if not path.exists():
        console.print("[grey58]no report yet[/grey58]")
        return
    console.print(Markdown(path.read_text(encoding="utf-8")))
    console.print(f"[grey58]{path}[/grey58]")


def main() -> None:
    app()
