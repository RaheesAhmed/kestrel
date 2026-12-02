"""Context compaction behavior."""

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from kestrel.context.compaction import compact, estimate_tokens


def test_keeps_small_history_intact():
    messages = [HumanMessage("hello"), AIMessage("hi")]
    assert compact(messages, 1000) == messages


def test_drops_old_messages_and_adds_notice():
    messages = [HumanMessage("x" * 4000), HumanMessage("y" * 400), AIMessage("z" * 100)]
    kept = compact(messages, 150)
    assert kept[0].content.startswith("[context]")
    assert kept[-1].content == "z" * 100
    assert estimate_tokens(kept) < 400


def test_never_starts_with_orphan_tool_message():
    messages = [
        AIMessage(
            content="",
            tool_calls=[{"name": "http_request", "args": {}, "id": "1"}],
        ),
        ToolMessage(content="ok", tool_call_id="1"),
        HumanMessage("w" * 2000),
    ]
    kept = compact(messages, 60)
    assert not isinstance(kept[0], ToolMessage)
