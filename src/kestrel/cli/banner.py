"""Startup banner."""

from rich.console import Console
from rich.text import Text

from kestrel.config import Settings
from kestrel.tools.scope import load_scope

_GLYPHS = {
    "K": ["██╗  ██╗", "██║ ██╔╝", "█████╔╝", "██╔═██╗", "██║  ██╗", "╚═╝  ╚═╝"],
    "E": ["███████╗", "██╔════╝", "█████╗  ", "██╔══╝  ", "███████╗", "╚══════╝"],
    "S": ["███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"],
    "T": ["████████╗", "╚══██╔══╝", "   ██║   ", "   ██║   ", "   ██║   ", "   ╚═╝   "],
    "R": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"],
    "L": ["██╗     ", "██║     ", "██║     ", "██║     ", "███████╗", "╚══════╝"],
}

_WIDTHS = {"K": 8, "E": 8, "S": 8, "T": 9, "R": 8, "L": 8}

_ROWS = [
    "".join(
        _GLYPHS[letter][line].ljust(_WIDTHS[letter]) for letter in "KESTREL"
    ).rstrip()
    for line in range(6)
]


def show_banner(console: Console, settings: Settings) -> None:
    for row in _ROWS:
        console.print(Text(row, style="bold #e6edf3"))
    console.print()
    console.print(Text("  authorized web security assessment", style="k.muted"))
    scope = load_scope()
    host = ", ".join(scope.allowed_hosts) or "no scope configured"
    meta = f"  {settings.model} · {scope.engagement} · {host}"
    console.print(Text(meta, style="k.faint"))
    console.print()
