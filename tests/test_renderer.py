"""Renderer filtering."""

import io

from langchain_core.messages import AIMessageChunk
from rich.console import Console
from rich.theme import Theme

from kestrel.cli.renderer import Renderer
from kestrel.cli.theme import PALETTE
from kestrel.costs import METER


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


def test_finish_note_does_not_repeat_a_long_answer():
    renderer, stream = make()
    renderer._event(
        {
            "type": "route",
            "next": "finish",
            "note": "HTTP/1.1 200 OK\nserver: LiteSpeed\ncontent-type: text/html",
        }
    )
    output = stream.getvalue()
    assert "finished" in output
    assert "LiteSpeed" not in output


def test_short_finish_note_is_shown():
    renderer, stream = make()
    renderer._event({"type": "route", "next": "finish", "note": "Answer delivered."})
    assert "Answer delivered." in stream.getvalue()


def test_usage_is_metered_even_for_supervisor():
    METER.reset()
    renderer, _ = make()
    worker = {"langgraph_checkpoint_ns": "web:x|agent:y", "langgraph_node": "agent"}
    boss = {"langgraph_checkpoint_ns": "supervisor:x", "langgraph_node": "supervisor"}
    reply = AIMessageChunk(
        content="hi",
        id="w1",
        usage_metadata={"input_tokens": 100, "output_tokens": 20, "total_tokens": 120},
    )
    route = AIMessageChunk(
        content='{"next": "finish"}',
        id="s1",
        usage_metadata={"input_tokens": 50, "output_tokens": 5, "total_tokens": 55},
    )
    renderer._message((reply, worker))
    renderer._message((route, boss))
    renderer._end_text()
    totals = METER.totals()
    assert totals.input_tokens == 150
    assert totals.output_tokens == 25
    METER.reset()
