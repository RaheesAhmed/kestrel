"""Bounded outbound HTTP client shared by tools."""

from __future__ import annotations

import asyncio

import httpx

from kestrel.config import get_settings
from kestrel.tools.scope import authorize

MAX_BODY = 64_000
DISPLAY_BODY = 6_000
USER_AGENT = "Kestrel/0.1 (authorized assessment)"


def format_response(url: str, response: httpx.Response) -> str:
    raw = response.content[:MAX_BODY]
    shown = raw[:DISPLAY_BODY].decode("utf-8", "replace")
    lines = [
        f"{response.http_version} {response.status_code} {response.reason_phrase}",
        f"url: {url}",
    ]
    lines.extend(f"{key}: {value}" for key, value in list(response.headers.items())[:40])
    size = len(response.content)
    visible = min(len(raw), DISPLAY_BODY)
    suffix = " (truncated)" if size > visible else ""
    lines.append(f"body: {size} bytes{suffix}")
    if shown.strip():
        lines.extend(["", shown])
    return "\n".join(lines)


async def fetch(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: str | None = None,
) -> tuple[str, httpx.Response | None]:
    method = (method or "GET").upper()
    ok, reason = await asyncio.to_thread(authorize, url, method)
    if not ok:
        return f"DENIED: {reason}", None

    settings = get_settings()
    request_headers = {"user-agent": USER_AGENT}
    request_headers.update(headers or {})
    try:
        async with httpx.AsyncClient(
            follow_redirects=False,
            timeout=settings.request_timeout,
            trust_env=False,
        ) as client:
            response = await client.request(
                method,
                url,
                headers=request_headers,
                content=body.encode() if body else None,
            )
    except httpx.HTTPError as exc:
        return f"ERROR: {type(exc).__name__}: {exc}", None
    return format_response(url, response), response
