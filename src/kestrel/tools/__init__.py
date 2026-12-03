"""Tool registry."""

from kestrel.memory.tools import recall_memory, remember_asset, remember_lesson
from kestrel.skills.tool import load_skill
from kestrel.tools.auth import session_clear, session_request
from kestrel.tools.dns import dns_lookup
from kestrel.tools.findings import list_findings, save_finding
from kestrel.tools.http import http_request
from kestrel.tools.js import js_analyze
from kestrel.tools.openapi import openapi_scan
from kestrel.tools.report import write_report
from kestrel.tools.scope import check_scope

ROLE_TOOLS = {
    "recon": [
        check_scope,
        dns_lookup,
        http_request,
        openapi_scan,
        js_analyze,
        list_findings,
        recall_memory,
        remember_asset,
        remember_lesson,
        load_skill,
    ],
    "web": [
        check_scope,
        http_request,
        session_request,
        session_clear,
        openapi_scan,
        js_analyze,
        list_findings,
        save_finding,
        recall_memory,
        remember_asset,
        remember_lesson,
        load_skill,
    ],
    "analyst": [
        check_scope,
        http_request,
        list_findings,
        save_finding,
        recall_memory,
        remember_lesson,
        load_skill,
    ],
    "reporter": [list_findings, write_report, recall_memory, load_skill],
}

ROLES = tuple(ROLE_TOOLS)


def tools_for(role: str) -> list:
    return ROLE_TOOLS[role]
