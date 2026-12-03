"""Rolling summary middleware."""

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from kestrel.context.compaction import shrink_tool_outputs
from kestrel.context.summarize import prepare


class FakeModel:
    def __init__(self, reply: str = "condensed") -> None:
        self.reply = reply
        self.calls = 0

    async def ainvoke(self, messages):
        self.calls += 1
        return AIMessage(content=self.reply)


async def test_under_budget_is_untouched():
    model = FakeModel()
    messages = [HumanMessage(content="hello"), AIMessage(content="hi")]
    kept, summary = await prepare(messages, 10_000, "", model)
    assert kept == messages
    assert summary == ""
    assert model.calls == 0


async def test_over_budget_summarises_old_messages():
    model = FakeModel()
    filler = "x" * 200
    messages = [HumanMessage(content=f"finding {index} {filler}") for index in range(12)]
    kept, summary = await prepare(messages, 400, "", model)
    assert model.calls == 1
    assert summary == "condensed"
    assert len(kept) < len(messages)
    assert kept[-1] is messages[-1]


async def test_summary_failure_falls_back_to_compaction():
    class Broken:
        async def ainvoke(self, messages):
            raise RuntimeError("model down")

    messages = [HumanMessage(content="y" * 400) for _ in range(10)]
    kept, summary = await prepare(messages, 200, "old summary", Broken())
    assert summary == "old summary"
    assert len(kept) < len(messages)


def test_tool_output_is_shrunk():
    big = ToolMessage(content="z" * 5_000, tool_call_id="c1", name="http_request")
    [shrunk] = shrink_tool_outputs([big])
    assert len(shrunk.content) < 2_500
    assert "tool output trimmed" in shrunk.content
    assert shrunk.tool_call_id == "c1"
