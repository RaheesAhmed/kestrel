"""Supervisor routing parser."""

from langchain_core.messages import AIMessage, HumanMessage

from kestrel.agents.supervisor import _turn_start, parse_route


def test_plain_json():
    route = parse_route('{"next": "recon", "instruction": "map it", "reason": "start"}')
    assert route == {"next": "recon", "instruction": "map it", "reason": "start"}


def test_fenced_and_aliased():
    assert parse_route('```json\n{"next": "Done"}\n```')["next"] == "finish"


def test_aliases_map_to_roles():
    assert parse_route('{"next": "web_app"}')["next"] == "web"
    assert parse_route('{"next": "analysis"}')["next"] == "analyst"


def test_rejects_garbage():
    assert parse_route("I will now test the target.") is None
    assert parse_route('{"next": "unknown"}') is None


def test_turn_start_detection():
    assert _turn_start([HumanMessage(content="scan the lab")])
    assert not _turn_start([HumanMessage(content="Task from supervisor: map it")])
    assert not _turn_start([AIMessage(content="done")])
