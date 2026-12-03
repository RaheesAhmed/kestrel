"""Authenticated session testing with an in-memory cookie jar."""

from __future__ import annotations

from http.cookies import SimpleCookie
from urllib.parse import urlparse

from langchain_core.tools import tool

from kestrel.tools.client import fetch

_jar: dict[str, dict[str, str]] = {}


def cookie_header(host: str) -> str:
    return "; ".join(f"{name}={value}" for name, value in _jar.get(host, {}).items())


def absorb_cookies(host: str, values: list[str]) -> None:
    jar = _jar.setdefault(host, {})
    for header in values:
        parsed = SimpleCookie()
        try:
            parsed.load(header)
        except Exception:  # noqa: BLE001 - malformed Set-Cookie is skipped
            continue
        for name, morsel in parsed.items():
            jar[name] = morsel.value


def reset_sessions() -> int:
    count = len(_jar)
    _jar.clear()
    return count


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower()


@tool
async def session_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: str | None = None,
) -> str:
    """Send an HTTP request that reuses cookies from earlier session calls.

    Log in with a POST first; the returned Set-Cookie values are kept by host and
    attached to later requests so authenticated pages can be tested.
    """
    host = _host(url)
    merged = dict(headers or {})
    stored = cookie_header(host)
    if stored and not any(key.lower() == "cookie" for key in merged):
        merged["cookie"] = stored

    text, response = await fetch(url, method, merged, body)
    if response is not None:
        absorb_cookies(host, response.headers.get_list("set-cookie"))
    return text


@tool
def session_clear() -> str:
    """Forget every stored session cookie."""
    count = reset_sessions()
    return f"cleared cookies for {count} host(s)"
