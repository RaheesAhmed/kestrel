"""OpenAPI document discovery and summarisation."""

from __future__ import annotations

from urllib.parse import urljoin

from langchain_core.tools import tool

from kestrel.tools.client import fetch

PATHS = ("/openapi.json", "/swagger.json", "/api/openapi.json", "/v3/api-docs")
MAX_OPERATIONS = 80
HTTP_VERBS = {"get", "post", "put", "patch", "delete", "head", "options"}


def summarize(spec: dict, base: str = "") -> str:
    info = spec.get("info") or {}
    title = str(info.get("title") or "untitled")
    version = str(info.get("version") or "").strip()
    servers = ", ".join(
        str(server.get("url") or "") for server in spec.get("servers") or []
    )
    lines = [
        f"openapi: {title} {version}".rstrip(),
        f"servers: {servers or base or 'not declared'}",
    ]

    count = 0
    for path, item in (spec.get("paths") or {}).items():
        if not isinstance(item, dict):
            continue
        for method, operation in item.items():
            if method.lower() not in HTTP_VERBS or not isinstance(operation, dict):
                continue
            count += 1
            if count > MAX_OPERATIONS:
                lines.append(f"… more than {MAX_OPERATIONS} operations")
                return "\n".join(lines)
            label = str(operation.get("summary") or operation.get("operationId") or "")
            suffix = f" - {label}" if label else ""
            lines.append(f"{method.upper()} {path}{suffix}")
    if count == 0:
        lines.append("no operations declared")
    lines.append(f"operations: {count}")
    return "\n".join(lines)


@tool
async def openapi_scan(base_url: str) -> str:
    """Find an OpenAPI or Swagger document and list its operations.

    Tries the common document paths on the given in-scope base URL.
    """
    base = base_url.rstrip("/") + "/"
    for path in PATHS:
        url = urljoin(base, path.lstrip("/"))
        _, response = await fetch(url, "GET", {"accept": "application/json"})
        if response is None or response.status_code >= 400:
            continue
        try:
            spec = response.json()
        except ValueError:
            continue
        if isinstance(spec, dict) and "paths" in spec:
            return f"document: {url}\n{summarize(spec, base_url)}"
    tried = ", ".join(PATHS)
    return f"no OpenAPI document found on {base_url} (tried {tried})"
