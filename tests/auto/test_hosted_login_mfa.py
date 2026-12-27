"""The hosted login page can finish an MFA sign-in instead of stopping at a notice."""
from pathlib import Path

from routers.auth import router as auth_router

_APP = Path(__file__).resolve().parents[2] / "app"
LOGIN_HTML = ((_APP / "hosted" / "login.html").read_text(encoding="utf-8")
              + (_APP / "static" / "hosted" / "login.js").read_text(encoding="utf-8"))


def test_validate_route_exists():
    paths = {(r.path, m) for r in auth_router.routes for m in getattr(r, "methods", ())}
    assert any(p.endswith("/mfa/validate") and m == "POST" for p, m in paths)


def test_page_asks_for_the_code_and_sends_the_token():
    assert 'id="li-mfa-code"' in LOGIN_HTML
    assert "/api/auth/mfa/validate" in LOGIN_HTML
    assert "mfa_token" in LOGIN_HTML and "autocomplete=\"one-time-code\"" in LOGIN_HTML


def test_page_explains_adaptive_step_up():
    assert "adaptive_mfa_required" in LOGIN_HTML
