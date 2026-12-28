import asyncio
from types import SimpleNamespace

from middleware.security_headers import _API_CSP, _DOCS_CSP, _HTML_CSP, SecurityHeadersMiddleware
from starlette.datastructures import MutableHeaders


def _csp(path, content_type):
    mw = SecurityHeadersMiddleware(app=None)
    resp = SimpleNamespace(headers=MutableHeaders({"content-type": content_type}))

    async def call_next(req):
        return resp

    req = SimpleNamespace(url=SimpleNamespace(path=path))
    asyncio.run(mw.dispatch(req, call_next))
    return resp.headers["content-security-policy"]


def test_html_pages_get_relaxed_csp():
    assert _csp("/login", "text/html; charset=utf-8") == _HTML_CSP
    assert "unsafe-inline" in _csp("/admin", "text/html")


def test_json_api_gets_strict_csp():
    assert _csp("/api/v1/commands", "application/json") == _API_CSP
    assert _API_CSP.startswith("default-src 'none'")


def test_docs_paths_get_docs_csp():
    assert _csp("/docs", "text/html") == _DOCS_CSP


def test_html_csp_allows_required_origins():
    for tok in ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.tailwindcss.com", "unsafe-inline"):
        assert tok in _HTML_CSP


def test_security_headers_middleware_wraps_rate_limiter():
    import main
    names = [m.cls.__name__ for m in main.app.user_middleware]
    assert "SecurityHeadersMiddleware" in names
    if "RateLimitMiddleware" in names:
        assert names.index("SecurityHeadersMiddleware") < names.index("RateLimitMiddleware")
