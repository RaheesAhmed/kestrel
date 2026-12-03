"""Bounded HTTP request tool with scope enforcement."""

from __future__ import annotations

from langchain_core.tools import tool

from kestrel.tools.client import fetch


@tool
async def http_request(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    body: str | None = None,
) -> str:
    """Send one HTTP request to an in-scope URL without following redirects.

    Returns the status line, response headers, and a bounded body excerpt.
    """
    text, _ = await fetch(url, method, headers, body)
    return text
