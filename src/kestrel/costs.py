"""Token usage and cost accounting."""

from __future__ import annotations

from dataclasses import dataclass

from kestrel.config import get_settings

PRICES: dict[str, tuple[float, float]] = {
    # USD per million tokens: (input, output)
    "gpt-oss-120b": (0.15, 0.75),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "claude-sonnet-4": (3.00, 15.00),
    "claude-3-5-haiku": (0.80, 4.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
    "llama-3.3-70b": (0.59, 0.79),
}


def model_label(role: str = "primary") -> str:
    settings = get_settings()
    spec = role == "fast" and settings.fast_model or settings.model
    return spec.strip().split(":", 1)[-1]


def price_for(model: str) -> tuple[float, float]:
    settings = get_settings()
    if settings.price_input > 0 or settings.price_output > 0:
        return settings.price_input, settings.price_output
    key = model.lower()
    for name, price in PRICES.items():
        if name in key:
            return price
    return 0.0, 0.0


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    price_in, price_out = price_for(model)
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost: float = 0.0


class Meter:
    def __init__(self) -> None:
        self.by_model: dict[str, Usage] = {}

    def record(self, model: str, input_tokens: int, output_tokens: int) -> None:
        if not input_tokens and not output_tokens:
            return
        usage = self.by_model.setdefault(model, Usage())
        usage.calls += 1
        usage.input_tokens += input_tokens
        usage.output_tokens += output_tokens
        usage.cost += estimate_cost(model, input_tokens, output_tokens)

    def totals(self) -> Usage:
        total = Usage()
        for usage in self.by_model.values():
            total.calls += usage.calls
            total.input_tokens += usage.input_tokens
            total.output_tokens += usage.output_tokens
            total.cost += usage.cost
        return total

    def reset(self) -> None:
        self.by_model.clear()


METER = Meter()


def delta(before: Usage, after: Usage) -> Usage:
    return Usage(
        calls=after.calls - before.calls,
        input_tokens=after.input_tokens - before.input_tokens,
        output_tokens=after.output_tokens - before.output_tokens,
        cost=after.cost - before.cost,
    )


def format_usage(usage: Usage, elapsed: float | None = None) -> str:
    parts = [
        f"↑ {usage.input_tokens:,} in",
        f"↓ {usage.output_tokens:,} out",
    ]
    if usage.cost > 0:
        parts.append(f"${usage.cost:.4f}")
    if elapsed is not None:
        parts.append(f"{elapsed:.1f}s")
    return " · ".join(parts)
