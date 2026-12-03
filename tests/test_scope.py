"""Scope guard behavior."""

import pytest
from pydantic import ValidationError

from kestrel import config
from kestrel.tools import scope as scope_mod


@pytest.fixture
def lab(tmp_path, monkeypatch):
    path = tmp_path / "scope.yaml"
    path.write_text(
        "engagement: test\n"
        "allowed_hosts: [localhost]\n"
        "schemes: [http]\n"
        "methods: [GET]\n"
        "allow_private: true\n"
        "max_requests_per_host: 2\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("KESTREL_SCOPE_PATH", str(path))
    config.get_settings.cache_clear()
    scope_mod.reset_counters()
    yield
    config.get_settings.cache_clear()


def test_allows_in_scope_request(lab):
    ok, reason = scope_mod.authorize("http://localhost:8000/", "GET")
    assert ok and reason == "allowed"


def test_denies_method(lab):
    ok, reason = scope_mod.authorize("http://localhost:8000/", "POST")
    assert not ok and "method" in reason


def test_denies_scheme(lab):
    ok, reason = scope_mod.authorize("https://localhost:8000/", "GET")
    assert not ok and "scheme" in reason


def test_denies_unknown_host(lab):
    ok, reason = scope_mod.authorize("http://example.com/", "GET")
    assert not ok and "scope" in reason


def test_enforces_request_budget(lab):
    assert scope_mod.authorize("http://localhost:8000/", "GET")[0]
    assert scope_mod.authorize("http://localhost:8000/", "GET")[0]
    ok, reason = scope_mod.authorize("http://localhost:8000/", "GET")
    assert not ok and "budget" in reason


def test_check_scope_does_not_spend_budget(lab):
    for _ in range(5):
        assert scope_mod.check_scope.invoke(
            {"url": "http://localhost:8000/", "method": "GET"}
        ).startswith("ALLOWED")


def test_confirm_methods_default(lab):
    scope = scope_mod.load_scope()
    assert {"POST", "PUT", "PATCH", "DELETE"} <= set(scope.confirm_methods)


def test_unknown_key_is_rejected(tmp_path):
    path = tmp_path / "scope.yaml"
    path.write_text(
        "engagement: typo\nallowed_hosts: [localhost]\nallowed_methods: [GET]\n",
        encoding="utf-8",
    )
    with pytest.raises(ValidationError):
        scope_mod.load_scope(path)
