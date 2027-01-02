"""Hosted pages run without 'unsafe-inline' script or style, and never slip back."""
import base64
import hashlib
import re
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import check_hosted_page
import hosted_csp
import main
from services import managed_login as managed_login_svc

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
    for name in ("nav.js", "esc.js", "actions.js", "net.js"):
        text = (ROOT / "app" / "static" / name).read_text(encoding="utf-8")
        assert hosted_csp.problems(f'<script src="/static/{name}"></script>') == [], name
        assert "eval(" not in text and "new Function" not in text, name


def test_no_page_script_keeps_its_own_offline_text():
    for js in (ROOT / "app" / "static" / "hosted").glob("*.js"):
        text = js.read_text(encoding="utf-8")
        assert "Cannot reach the server" not in text, js.name
        assert "Failed to fetch" not in text, js.name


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


def test_strict_policy_has_no_unsafe_style_source():
    style_src = hosted_csp.STRICT_CSP.split("style-src", 1)[1].split(";", 1)[0]
    assert style_src.strip() == "'self'"


def test_checker_finds_inline_styles():
    assert "page: <style> block" in hosted_csp.problems("<style>a{}</style>")
    assert any("style=" in p for p in hosted_csp.problems('<div style="color:red">'))
    js = '<script>x.innerHTML = `<i style=\\"a\\">`; document.createElement("style"); e.setAttribute("style", s)</script>'
    found = hosted_csp.problems(js)
    assert any("style=" in p for p in found)
    assert "page: inline style built in script" in found
    # The CSSOM is outside CSP, so setting element.style stays allowed.
    assert hosted_csp.problems('<p class="a">x</p><script src="/static/nav.js"></script>') == []
    assert not any("style" in p for p in hosted_csp.problems("<script>el.style.width = w;</script>"))


def test_checker_finds_unquoted_attributes_in_tags_only():
    assert any("style=" in p for p in hosted_csp.problems("<div style=color:red>x</div>"))
    assert any("handler" in p for p in hosted_csp.problems("<b onclick=go()>x</b>"))
    # Escaped sample code is text, not a tag.
    assert hosted_csp.problems("<pre>&lt;b onClick={f} style={s}&gt;</pre>") == []


@pytest.mark.parametrize("script", sorted((hosted_csp.STATIC_DIR).rglob("*.js")), ids=lambda p: p.name)
def test_every_static_script_is_inline_free(script):
    # Covers scripts no page loads yet, and ones pulled in by other scripts.
    assert hosted_csp.script_problems(script) == []


def test_login_policy_refuses_a_policy_it_cannot_extend(monkeypatch):
    monkeypatch.setattr(managed_login_svc, "STRICT_CSP", "default-src 'self'; style-src 'none';")
    with pytest.raises(RuntimeError):
        managed_login_svc.login_csp("<style>a{}</style>")


_LINK = re.compile(r'<link rel="stylesheet" href="([^"]+)"')


@pytest.mark.parametrize("stem", STRICT_PAGES)
def test_page_links_its_own_layered_stylesheets(stem):
    html = (ROOT / "app" / "hosted" / f"{stem}.html").read_text(encoding="utf-8")
    assert _LINK.findall(html) == [
        "/static/fonts/fonts.css",
        f"/static/hosted/{stem}.css",
        "/static/hosted/utilities.css",
    ]
    css = (ROOT / "app" / "static" / "hosted" / f"{stem}.css").read_text(encoding="utf-8")
    # Tailwind is imported into the page layer, never linked unlayered: an unlayered
    # copy would override every page rule (its reset clears borders and padding).
    if "tailwind.css" in css:
        assert '@import url("/static/tailwind.css") layer(page);' in css


def test_utilities_stay_unlayered_and_plain():
    css = (ROOT / "app" / "static" / "hosted" / "utilities.css").read_text(encoding="utf-8")
    assert "@layer" not in css and "!important" not in css


def _hash(block: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(block.encode()).digest()).decode() + "'"


def test_login_policy_allows_only_its_own_style_by_hash():
    html = "<html><style>\n body{color:red}\n</style><style>p{}</style></html>"
    policy = managed_login_svc.login_csp(html)
    style_src = policy.split("style-src", 1)[1].split(";", 1)[0]
    assert style_src.split() == ["'self'", _hash("\n body{color:red}\n"), _hash("p{}")]
    assert "unsafe" not in policy
    assert policy.replace(style_src, " 'self'") == hosted_csp.STRICT_CSP
    assert managed_login_svc.login_csp("<p>no style</p>") == hosted_csp.STRICT_CSP


@pytest.mark.asyncio
async def test_login_page_is_served_with_its_hash_policy(monkeypatch):
    html = "<!DOCTYPE html><html><head><style>body{margin:0}</style></head><body></body></html>"

    async def fake_page(db, slug):
        return object(), object()

    monkeypatch.setattr(managed_login_svc, "get_or_create_page_by_slug", fake_page)
    monkeypatch.setattr(managed_login_svc, "render_login_html", lambda *a, **k: html)
    transport = httpx.ASGITransport(app=main.app)
    async with httpx.AsyncClient(transport=transport, base_url="https://app.example.test") as client:
        page = await client.get("/app/demo/login")
    assert page.status_code == 200
    assert page.headers["Content-Security-Policy"] == managed_login_svc.login_csp(html)
    assert _hash("body{margin:0}") in page.headers["Content-Security-Policy"]
