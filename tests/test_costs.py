"""Token and cost accounting."""

import pytest

from kestrel import config
from kestrel.costs import METER, Meter, delta, estimate_cost, price_for


@pytest.fixture(autouse=True)
def clean_settings():
    config.get_settings.cache_clear()
    yield
    config.get_settings.cache_clear()


def test_known_model_price():
    assert price_for("openai/gpt-oss-120b") == (0.15, 0.75)
    assert price_for("unknown-model") == (0.0, 0.0)


def test_cost_math():
    cost = estimate_cost("openai/gpt-oss-120b", 1_000_000, 1_000_000)
    assert cost == pytest.approx(0.90)


def test_price_override(monkeypatch):
    monkeypatch.setenv("KESTREL_PRICE_INPUT", "1")
    monkeypatch.setenv("KESTREL_PRICE_OUTPUT", "2")
    config.get_settings.cache_clear()
    assert price_for("anything") == (1.0, 2.0)


def test_meter_aggregates():
    meter = Meter()
    meter.record("m", 100, 10)
    meter.record("m", 50, 5)
    totals = meter.totals()
    assert totals.calls == 2
    assert totals.input_tokens == 150
    assert totals.output_tokens == 15


def test_delta_and_global_meter():
    METER.reset()
    before = METER.totals()
    METER.record("m", 10, 2)
    change = delta(before, METER.totals())
    assert change.input_tokens == 10
    assert change.output_tokens == 2
    METER.reset()
