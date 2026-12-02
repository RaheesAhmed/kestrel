"""DNS lookups for in-scope hosts."""

from __future__ import annotations

import dns.asyncresolver
import dns.exception
import dns.resolver
from langchain_core.tools import tool

from kestrel.tools.scope import authorize_host

DEFAULT_TYPES = ["A", "AAAA", "CNAME", "MX", "TXT", "NS"]


@tool
async def dns_lookup(host: str, record_types: list[str] | None = None) -> str:
    """Resolve DNS records for an in-scope host.

    Defaults to A, AAAA, CNAME, MX, TXT and NS. Returns one line per record.
    """
    ok, reason = authorize_host(host)
    if not ok:
        return f"DENIED: {reason}"

    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = 5.0
    lines = [f"records for {host}:"]
    for record_type in record_types or DEFAULT_TYPES:
        record_type = record_type.upper()
        try:
            answers = await resolver.resolve(host, record_type)
        except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
            continue
        except dns.exception.DNSException as exc:
            lines.append(f"  {record_type}: error {type(exc).__name__}")
            continue
        lines.extend(f"  {record_type}: {answer.to_text()}" for answer in answers)
    if len(lines) == 1:
        lines.append("  no records returned")
    return "\n".join(lines)
