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


def test_html_pages_get_strict_csp():
    assert _csp("/login", "text/html; charset=utf-8") == _HTML_CSP
    assert "unsafe-inline" not in _csp("/admin", "text/html")


def test_json_api_gets_strict_csp():
    assert _csp("/api/v1/commands", "application/json") == _API_CSP
    assert _API_CSP.startswith("default-src 'none'")


def test_docs_paths_get_docs_csp():
    assert _csp("/docs", "text/html") == _DOCS_CSP


def test_html_csp_is_same_origin_only():
    # Fonts and styles are bundled under /static, so hosted pages need no outside origin.
    assert "unsafe-inline" not in _HTML_CSP
    for tok in ("https:", "fonts.googleapis.com", "fonts.gstatic.com", "cdn.tailwindcss.com"):
        assert tok not in _HTML_CSP


def test_hosted_pages_load_no_outside_fonts():
    from pathlib import Path
    hosted = Path(__file__).resolve().parents[2] / "app" / "hosted"
    pages = sorted(hosted.glob("*.html"))
    assert pages
    for page in pages:
        text = page.read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in text and "fonts.gstatic.com" not in text, page.name
    fonts = hosted.parent / "static" / "fonts"
    css = (fonts / "fonts.css").read_text(encoding="utf-8")
    for name in ("inter-latin-wght-normal.woff2", "jetbrains-mono-latin-wght-normal.woff2"):
        assert name in css and (fonts / name).is_file()


def test_security_headers_middleware_wraps_rate_limiter():
    import main
    names = [m.cls.__name__ for m in main.app.user_middleware]
    assert "SecurityHeadersMiddleware" in names
    if "RateLimitMiddleware" in names:
        assert names.index("SecurityHeadersMiddleware") < names.index("RateLimitMiddleware")
