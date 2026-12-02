"""Supervisor routing parser."""

from kestrel.agents.supervisor import parse_route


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
