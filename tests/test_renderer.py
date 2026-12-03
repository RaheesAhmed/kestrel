"""Renderer filtering."""

import io

from langchain_core.messages import AIMessageChunk
from rich.console import Console

from kestrel.cli.renderer import Renderer


def make() -> tuple[Renderer, io.StringIO]:
    stream = io.StringIO()
    console = Console(file=stream, width=120, force_terminal=False)
    return Renderer(console), stream


def test_supervisor_json_is_hidden():
    renderer, stream = make()
    chunk = AIMessageChunk(content='{"next": "recon"}', id="s1")
    metadata = {
        "langgraph_checkpoint_ns": "supervisor:abc",
        "langgraph_node": "supervisor",
    }
    renderer._message((chunk, metadata))
    assert stream.getvalue() == ""


def test_worker_text_is_labelled():
    renderer, stream = make()
    chunk = AIMessageChunk(content="mapping hosts", id="w1")
    metadata = {"langgraph_checkpoint_ns": "recon:x|agent:y", "langgraph_node": "agent"}
    renderer._message((chunk, metadata))
    renderer._end_text()
    output = stream.getvalue()
    assert "recon" in output
    assert "mapping hosts" in output
