"""The sign-in page asks the server whether to show Create account."""
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [True, False])
async def test_login_options_reports_registration(monkeypatch, enabled):
    from main import app

    from config import get_settings
    monkeypatch.setattr(get_settings(), "enable_public_registration", enabled)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/api/auth/login-options")
    assert r.status_code == 200
    assert r.json() == {"registration": enabled}


def test_login_page_has_no_dead_google_button():
    html = (ROOT / "app/hosted/login.html").read_text(encoding="utf-8")
    js = (ROOT / "app/static/hosted/login.js").read_text(encoding="utf-8")
    assert "oauthLogin" not in html and "oauthLogin" not in js
    assert "/api/v1/oauth/" not in js
    assert "/api/auth/login-options" in js and 'id="register-tab"' in html
