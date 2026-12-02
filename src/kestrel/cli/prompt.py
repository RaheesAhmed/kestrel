"""Prompt session factory."""

from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style

_STYLE = Style.from_dict({"prompt": "#5eead4 bold"})


def make_session(history: Path) -> PromptSession:
    return PromptSession(
        history=FileHistory(str(history)),
        style=_STYLE,
        enable_history_search=False,
        mouse_support=False,
    )
