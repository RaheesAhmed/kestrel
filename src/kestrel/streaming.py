"""Custom stream events for the CLI renderer."""

from langgraph.config import get_stream_writer


def emit(payload: dict) -> None:
    try:
        writer = get_stream_writer()
    except Exception:  # noqa: BLE001 - no stream context outside a graph run
        return
    writer(payload)
