"""Discovery helpers for OpenAPI and JavaScript bundles."""

from kestrel.tools.js import extract_endpoints, script_sources
from kestrel.tools.openapi import summarize


def test_script_sources_are_unique():
    html = (
        '<script src="/app.js"></script>'
        '<script src="/app.js"></script>'
        '<script src="https://cdn.example.com/vendor.js"></script>'
    )
    assert script_sources(html) == ["/app.js", "https://cdn.example.com/vendor.js"]


def test_extract_endpoints_dedupes():
    bundle = (
        'fetch("/api/users");'
        'const base = "https://api.example.com/v1/items";'
        '"/api/users"'
    )
    found = extract_endpoints(bundle)
    assert "/api/users" in found
    assert "https://api.example.com/v1/items" in found
    assert found.count("/api/users") == 1


def test_summarize_openapi_lists_operations():
    spec = {
        "info": {"title": "Demo", "version": "1.0"},
        "servers": [{"url": "https://example.com"}],
        "paths": {
            "/users": {
                "get": {"summary": "List users"},
                "post": {"operationId": "createUser"},
            }
        },
    }
    text = summarize(spec)
    assert "openapi: Demo 1.0" in text
    assert "GET /users - List users" in text
    assert "POST /users - createUser" in text
    assert "operations: 2" in text
