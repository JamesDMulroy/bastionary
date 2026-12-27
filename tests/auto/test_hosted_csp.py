"""Hosted pages run without 'unsafe-inline' scripts once converted, and never slip back."""
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import check_hosted_page  # noqa: E402
import hosted_csp  # noqa: E402
import main  # noqa: E402

# Every hosted page runs under the strict policy: none may carry inline script or handlers.
STRICT_PAGES = sorted(p.stem for p in (ROOT / "app" / "hosted").glob("*.html"))


def test_every_hosted_page_is_checked():
    assert len(STRICT_PAGES) >= 50


@pytest.mark.parametrize("stem", STRICT_PAGES)
def test_converted_page_has_no_inline_script(stem):
    assert check_hosted_page.check(stem) == []


def test_no_page_carries_an_inline_script_block():
    for page in (ROOT / "app" / "hosted").glob("*.html"):
        problems = hosted_csp.problems(page.read_text(encoding="utf-8"))
        assert "inline <script>" not in problems, page.name


def test_shared_scripts_build_no_inline_handlers():
    for name in ("nav.js", "esc.js", "actions.js"):
        text = (ROOT / "app" / "static" / name).read_text(encoding="utf-8")
        assert hosted_csp.problems(f'<script src="/static/{name}"></script>') == [], name
        assert "eval(" not in text and "new Function" not in text, name


def test_checker_finds_handlers_in_template_strings():
    html = '<script>x.innerHTML = `<b onclick="go()">`;</script><a href="javascript:void 0">'
    found = hosted_csp.problems(html)
    assert "inline <script>" in found
    assert any("handler" in p for p in found)
    assert any("javascript:" in p for p in found)


def test_strict_policy_has_no_unsafe_script_source():
    script_src = hosted_csp.STRICT_CSP.split("script-src", 1)[1].split(";", 1)[0]
    assert "unsafe" not in script_src and "http" not in script_src


@pytest.mark.asyncio
async def test_converted_page_is_served_with_the_strict_policy():
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="https://app.example.test") as client:
        page = await client.get("/status")
        script = await client.get("/static/hosted/status.js")
    assert page.status_code == 200
    assert page.headers["Content-Security-Policy"] == hosted_csp.STRICT_CSP
    assert script.status_code == 200
    assert script.headers["Cache-Control"] == "no-cache"
