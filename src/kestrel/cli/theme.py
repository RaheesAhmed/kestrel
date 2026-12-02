"""Console and palette."""

import contextlib
import sys

from rich.console import Console
from rich.theme import Theme

PALETTE = {
    "k.accent": "#5eead4",
    "k.muted": "#6b7280",
    "k.faint": "#3f3f46",
    "k.recon": "#22d3ee",
    "k.web": "#c084fc",
    "k.analyst": "#fbbf24",
    "k.reporter": "#4ade80",
}


def _utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, ValueError):
            stream.reconfigure(encoding="utf-8")


def make_console() -> Console:
    _utf8_console()
    return Console(
        theme=Theme(PALETTE),
        highlight=False,
        soft_wrap=True,
        legacy_windows=False,
    )
