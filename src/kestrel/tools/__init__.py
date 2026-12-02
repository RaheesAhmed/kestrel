"""Tool registry."""

from kestrel.tools.dns import dns_lookup
from kestrel.tools.findings import list_findings, save_finding
from kestrel.tools.http import http_request
from kestrel.tools.report import write_report
from kestrel.tools.scope import check_scope

ROLE_TOOLS = {
    "recon": [check_scope, dns_lookup, http_request, list_findings],
    "web": [check_scope, http_request, list_findings, save_finding],
    "analyst": [check_scope, http_request, list_findings, save_finding],
    "reporter": [list_findings, write_report],
}

ROLES = tuple(ROLE_TOOLS)


def tools_for(role: str) -> list:
    return ROLE_TOOLS[role]
