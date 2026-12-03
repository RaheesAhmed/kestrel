"""Renderer filtering."""

import io

from langchain_core.messages import AIMessageChunk
from rich.console import Console
from rich.theme import Theme

from kestrel.cli.renderer import Renderer
from kestrel.cli.theme import PALETTE


def make() -> tuple[Renderer, io.StringIO]:
    stream = io.StringIO()
    console = Console(
        theme=Theme(PALETTE), file=stream, width=120, force_terminal=False
    )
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


def test_reasoning_streams_before_answer():
    renderer, stream = make()
    metadata = {"langgraph_checkpoint_ns": "recon:x|agent:y", "langgraph_node": "agent"}
    thinking = AIMessageChunk(
        content="", additional_kwargs={"reasoning_content": "checking host"}, id="r1"
    )
    answer = AIMessageChunk(content="host is up", id="r1")
    renderer._message((thinking, metadata))
    renderer._message((answer, metadata))
    renderer._end_text()
    output = stream.getvalue()
    assert "thinking" in output and "checking host" in output
    assert "response" in output and "host is up" in output


def test_response_is_rendered_as_markdown():
    renderer, stream = make()
    metadata = {"langgraph_checkpoint_ns": "web:x|agent:y", "langgraph_node": "agent"}
    chunk = AIMessageChunk(content="**bold** and `code`", id="md")
    renderer._message((chunk, metadata))
    renderer._end_text()
    output = stream.getvalue()
    assert "bold" in output and "code" in output
    assert "**bold**" not in output
