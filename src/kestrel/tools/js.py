"""JavaScript bundle analysis."""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from langchain_core.tools import tool

from kestrel.tools.client import MAX_BODY, fetch

_SCRIPT = re.compile(r"""<script[^>]+src=["']([^"']+)["']""", re.IGNORECASE)
_ENDPOINT = re.compile(
    r"""["'`](/(?:api|v\d+|graphql|rest|admin|internal)[^"'`\s]{0,120})["'`]"""
)
_ABSOLUTE = re.compile(r"""https?://[^\s"'`<>]{5,160}""")
MAX_SCRIPTS = 8
MAX_ENDPOINTS = 60


def script_sources(html: str) -> list[str]:
    found: list[str] = []
    for src in _SCRIPT.findall(html):
        if src not in found:
            found.append(src)
    return found


def extract_endpoints(text: str) -> list[str]:
    found: list[str] = []
    for match in [*_ENDPOINT.findall(text), *_ABSOLUTE.findall(text)]:
        value = match.rstrip(".,;)")
        if value not in found:
            found.append(value)
    return found[:MAX_ENDPOINTS]


@tool
async def js_analyze(url: str) -> str:
    """Fetch a page and its same-host scripts, then list embedded endpoints.

    Use it to map API routes and hidden paths referenced by a JavaScript bundle.
    """
    page_host = (urlparse(url).hostname or "").lower()
    text, response = await fetch(url, "GET")
    if response is None:
        return text

    html = response.content[:MAX_BODY].decode("utf-8", "replace")
    sources = script_sources(html)
    endpoints = extract_endpoints(html)
    fetched = 0
    skipped = 0
    for source in sources[:MAX_SCRIPTS]:
        if urlparse(source).hostname and urlparse(source).hostname.lower() != page_host:
            skipped += 1
            continue
        script_url = urljoin(url, source)
        _, script = await fetch(script_url, "GET")
        if script is None:
            skipped += 1
            continue
        fetched += 1
        body = script.content[:MAX_BODY].decode("utf-8", "replace")
        for endpoint in extract_endpoints(body):
            if endpoint not in endpoints and len(endpoints) < MAX_ENDPOINTS:
                endpoints.append(endpoint)

    lines = [
        f"page: {url}",
        f"scripts: {len(sources)} found, {fetched} scanned, {skipped} skipped",
        "endpoints:",
    ]
    lines.extend(f"- {endpoint}" for endpoint in endpoints)
    if not endpoints:
        lines.append("- none found")
    return "\n".join(lines)
