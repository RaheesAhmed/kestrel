"""Custom stream events for the CLI renderer."""

from langgraph.config import get_stream_writer


def emit(payload: dict) -> None:
    try:
        writer = get_stream_writer()
    except RuntimeError:
        return
    writer(payload)
