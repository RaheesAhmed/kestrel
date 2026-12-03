"""Engagement scope and the deterministic authorization guard."""

from __future__ import annotations

import ipaddress
import socket
import threading
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import yaml
from langchain_core.tools import tool
from pydantic import BaseModel, ConfigDict, Field

from kestrel.config import get_settings


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    engagement: str = "unnamed"
    allowed_hosts: list[str] = Field(default_factory=list)
    schemes: list[str] = Field(default_factory=lambda: ["http", "https"])
    methods: list[str] = Field(default_factory=lambda: ["GET", "HEAD", "OPTIONS"])
    confirm_methods: list[str] = Field(
        default_factory=lambda: ["POST", "PUT", "PATCH", "DELETE"]
    )
    allow_private: bool = False
    max_requests_per_host: int = 200


def load_scope(path: Path | None = None) -> Scope:
    path = path or get_settings().scope_path
    if not path.exists():
        return Scope()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Scope.model_validate(data)


def scope_text() -> str:
    scope = load_scope()
    return "\n".join(
        [
            f"engagement: {scope.engagement}",
            f"allowed_hosts: {', '.join(scope.allowed_hosts) or 'none'}",
            f"schemes: {', '.join(scope.schemes)}",
            f"methods: {', '.join(scope.methods)}",
            f"confirm_methods: {', '.join(scope.confirm_methods)}",
            f"private_addresses: {'allowed' if scope.allow_private else 'blocked'}",
            f"request_budget_per_host: {scope.max_requests_per_host}",
        ]
    )


def _match(pattern: str, host: str) -> bool:
    pattern = pattern.strip().lower().rstrip(".")
    host = host.lower().rstrip(".")
    if pattern.startswith("*."):
        return host.endswith(pattern[1:]) and host != pattern[2:]
    return host == pattern


def _address_allowed(address: str, allow_private: bool) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    if ip.is_multicast or ip.is_unspecified:
        return False
    if allow_private:
        return True
    return not (
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
    )


def _resolved_addresses(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None)
    return sorted({info[4][0] for info in infos})


_counts: Counter[str] = Counter()
_lock = threading.Lock()


def reset_counters() -> None:
    with _lock:
        _counts.clear()


def _evaluate(host: str, count: bool) -> tuple[bool, str]:
    scope = load_scope()
    host = (host or "").lower().rstrip(".")
    if not host:
        return False, "no host in target"
    if not any(_match(pattern, host) for pattern in scope.allowed_hosts):
        return False, f"host '{host}' is not in the engagement scope"
    try:
        addresses = _resolved_addresses(host)
    except OSError as exc:
        return False, f"cannot resolve '{host}': {exc}"
    blocked = [
        address for address in addresses
        if not _address_allowed(address, scope.allow_private)
    ]
    if blocked:
        return False, f"'{host}' resolves to blocked address {blocked[0]}"
    if not count:
        return True, "allowed"
    with _lock:
        if _counts[host] >= scope.max_requests_per_host:
            return False, f"request budget for '{host}' exhausted"
        _counts[host] += 1
    return True, "allowed"


def authorize(url: str, method: str = "GET") -> tuple[bool, str]:
    scope = load_scope()
    parsed = urlparse(url)
    if parsed.scheme not in scope.schemes:
        return False, f"scheme '{parsed.scheme}' is not allowed"
    if (method or "GET").upper() not in {item.upper() for item in scope.methods}:
        return False, f"method '{method}' is not allowed"
    return _evaluate(parsed.hostname or "", count=True)


def authorize_host(host: str) -> tuple[bool, str]:
    return _evaluate(host, count=True)


def host_in_scope(host: str) -> bool:
    scope = load_scope()
    host = (host or "").lower().rstrip(".")
    return bool(host) and any(_match(pattern, host) for pattern in scope.allowed_hosts)


@tool
def check_scope(url: str, method: str = "GET") -> str:
    """Check whether a URL and HTTP method are inside the authorized scope.

    Call before testing any new host. Returns ALLOWED or DENIED with the reason.
    """
    ok, reason = _evaluate(urlparse(url).hostname or "", count=False)
    if ok:
        scope = load_scope()
        if urlparse(url).scheme not in scope.schemes:
            ok, reason = False, f"scheme '{urlparse(url).scheme}' is not allowed"
        elif method.upper() not in {item.upper() for item in scope.methods}:
            ok, reason = False, f"method '{method}' is not allowed"
    return f"{'ALLOWED' if ok else 'DENIED'}: {reason}"
