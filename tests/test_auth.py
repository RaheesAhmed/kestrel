"""Cookie jar helpers for session testing."""

from kestrel.tools import auth


def test_store_and_reuse_cookies():
    auth.reset_sessions()
    auth.absorb_cookies(
        "example.com", ["sid=abc; Path=/; HttpOnly", "theme=dark; Path=/"]
    )
    header = auth.cookie_header("example.com")
    assert "sid=abc" in header
    assert "theme=dark" in header
    assert auth.cookie_header("other.com") == ""
    assert auth.reset_sessions() == 1
    assert auth.cookie_header("example.com") == ""


def test_malformed_set_cookie_is_skipped():
    auth.reset_sessions()
    auth.absorb_cookies("example.com", ["not a cookie", "ok=1"])
    assert auth.cookie_header("example.com") == "ok=1"
    auth.reset_sessions()
