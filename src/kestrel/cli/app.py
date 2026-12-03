"""Kestrel command line."""

from __future__ import annotations

import asyncio

import typer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from kestrel.cli.banner import show_banner
from kestrel.cli.chat import chat
from kestrel.cli.prompt import make_session
from kestrel.cli.theme import make_console
from kestrel.config import get_settings
from kestrel.exports import export_json, export_sarif
from kestrel.graph import build_graph
from kestrel.tools.client import aclose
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


async def _run(console, settings) -> None:
    database = settings.home / "checkpoints.db"
    async with AsyncSqliteSaver.from_conn_string(str(database)) as saver:
        graph = build_graph(checkpointer=saver)
        try:
            await chat(console, graph, make_session(settings.home / "history"), settings)
        finally:
            await aclose()


def _session() -> None:
    console = make_console()
    settings = get_settings()
    show_banner(console, settings)
    settings.ensure_dirs()
    try:
        scope_text()
    except ValueError as exc:
        console.print(
            Panel(
                f"{exc}\n\n{settings.scope_path.resolve()}",
                title="[red]invalid scope file[/red]",
                border_style="red",
            )
        )
        raise typer.Exit(1) from exc
    try:
        asyncio.run(_run(console, settings))
    except (RuntimeError, ValueError) as exc:
        console.print(
            Panel(
                str(exc),
                title="[red]model not configured[/red]",
                border_style="red",
            )
        )
        raise typer.Exit(1) from exc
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


@app.command("export")
def export_command() -> None:
    """Write findings.json and findings.sarif."""
    console = make_console()
    json_path = export_json()
    sarif_path = export_sarif()
    console.print(f"[white]{json_path}[/white]")
    console.print(f"[white]{sarif_path}[/white]")


def main() -> None:
    app()
