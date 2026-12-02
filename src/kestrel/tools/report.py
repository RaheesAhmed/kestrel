"""Report writer."""

from langchain_core.tools import tool

from kestrel.config import get_settings


@tool
def write_report(markdown: str) -> str:
    """Write the engagement report to the workspace and return its path.

    Pass the complete Markdown report.
    """
    settings = get_settings()
    settings.ensure_dirs()
    path = settings.report_path
    path.write_text(markdown, encoding="utf-8")
    return f"report written: {path} ({len(markdown)} chars)"
