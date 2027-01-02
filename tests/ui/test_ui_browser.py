"""Browser checks for the hosted pages: error, denied and offline states,
confirm before destroying, and a real sign-in click-flow.

A workstation gate, not a CI one: the CI runner caps each step at 3 GiB of
address space, where headless Chromium cannot start, so these skip there.
Set up once with `pip install -r requirements-ui.txt`; an installed Edge or
Chrome is used, or run `python -m playwright install chromium`.
Run: `BASTION_DEBUG=true python -m pytest -q tests/ui`.
To run the sign-in flow against a Bastionary that is already running (for example
one on Postgres), set BASTION_UI_BASE_URL, BASTION_UI_ADMIN_EMAIL and
BASTION_UI_ADMIN_PASSWORD; the test then starts no server of its own.
"""

import json
import mimetypes
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

APP = pathlib.Path(__file__).resolve().parents[2] / "app"
PAGES = re.findall(r'\("(/[^"]*)",\s*"([a-z\-]+\.html)"\)',
                   (APP / "main.py").read_text(encoding="utf-8"))
ORIGIN = "http://ui.test"


def _reply(status, code, message):
    body = json.dumps({"ok": False, "error": {"code": code, "message": message}})
    return lambda route: route.fulfill(status=status, content_type="application/json", body=body)


STATES = {
    "error": _reply(500, "INTERNAL_ERROR", "Server fell over"),
    "denied": _reply(403, "FORBIDDEN", "You do not have permission"),
    "offline": lambda route: route.abort("internetdisconnected"),
}
SHOWN = {
    "error": re.compile("Server fell over"),
    "denied": re.compile("You do not have permission"),
    "offline": re.compile("Cannot reach the server"),
}
# Pages that fetch their data as soon as they open (the rest are forms).
LOADS_ON_OPEN = ["/flows", "/channels", "/system", "/sessions"]


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        last = None
        for channel in ("msedge", "chrome", None):
            try:
                b = p.chromium.launch(channel=channel, headless=True)
                break
            except Exception as e:  # try the next browser
                last = e
        else:
            pytest.skip(f"no headless browser can start here: {str(last)[:120]}")
        yield b
        b.close()


def _open(browser, path, api, signed_in=True):
    """Open a hosted page served from the source tree, with /api/ answered by `api`."""
    filename = dict(PAGES)[path]
    ctx = browser.new_context()
    if signed_in:
        ctx.add_init_script("try { sessionStorage.setItem('bastionary_token','ui.test.token'); } catch {}")
    sent = []

    def handle(route):
        url_path = "/" + route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
        if url_path.startswith(("/api/", "/oauth/", "/auth/")):
            sent.append(route.request.post_data or "")
            return api(route)
        if url_path.startswith("/static/"):
            file = APP / "static" / url_path[len("/static/"):]
        elif url_path == path:
            file = APP / "hosted" / filename
        else:
            return route.fulfill(status=404, body="")
        if not file.is_file():
            return route.fulfill(status=404, body="")
        kind = mimetypes.guess_type(str(file))[0] or "text/html"
        return route.fulfill(status=200, body=file.read_bytes(), content_type=kind)

    ctx.route("**/*", handle)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)[:160]))
    page.goto(ORIGIN + path, wait_until="domcontentloaded", timeout=10000)
    page.wait_for_timeout(700)
    return ctx, page, errors, sent


@pytest.mark.parametrize("state", sorted(STATES))
@pytest.mark.parametrize("path", [p for p, _ in PAGES if p not in ("/signup", "/docs-site")])
def test_no_uncaught_errors(browser, path, state):
    ctx, page, errors, _ = _open(browser, path, STATES[state])
    try:
        assert not errors, f"{path} ({state}): {errors}"
        text = page.inner_text("body")
        assert "[object Object]" not in text
        assert "Failed to fetch" not in text, f"{path} ({state}) shows the browser's bare error"
    finally:
        ctx.close()


@pytest.mark.parametrize("state", sorted(STATES))
@pytest.mark.parametrize("path", LOADS_ON_OPEN)
def test_pages_that_load_show_the_failure(browser, path, state):
    ctx, page, _, _ = _open(browser, path, STATES[state])
    try:
        assert SHOWN[state].search(page.inner_text("body")), f"{path} hides the {state} state"
    finally:
        ctx.close()


def test_revoking_a_session_asks_first(browser):
    ok = json.dumps({"ok": True, "data": {"sessions": []}})
    ctx, page, _, sent = _open(browser, "/sessions",
                               lambda r: r.fulfill(status=200, content_type="application/json", body=ok))
    try:
        page.fill("#revoke-id", "session-1")
        page.once("dialog", lambda d: d.dismiss())
        page.click("[data-click='revokeSession']")
        page.wait_for_timeout(300)
        assert not [s for s in sent if "SESSION.REVOKE" in s], "revoked without asking"
        page.once("dialog", lambda d: d.accept())
        page.click("[data-click='revokeSession']")
        page.wait_for_timeout(300)
        assert [s for s in sent if "SESSION.REVOKE" in s], "confirming did not revoke"
    finally:
        ctx.close()



def _ok(data):
    body = json.dumps({"ok": True, "data": data})
    return lambda route: route.fulfill(status=200, content_type="application/json", body=body)


@pytest.mark.parametrize("path", [p for p, _ in PAGES if p not in ("/signup", "/docs-site")])
def test_page_keeps_its_own_ids(browser, path):
    """Shared scripts must never rename an element the page's CSS and script look up."""
    ids = set(re.findall(r'\bid="([^"]+)"', (APP / "hosted" / dict(PAGES)[path]).read_text(encoding="utf-8")))
    # Signed in, the landing page moves on to /admin, so it is checked signed out.
    ctx, page, _, _ = _open(browser, path, _ok({}), signed_in=path != "/")
    try:
        missing = page.evaluate("ids => ids.filter(i => !document.getElementById(i))", sorted(ids))
        assert not missing, f"{path} lost ids {missing}"
    finally:
        ctx.close()


def test_consent_without_a_request_hides_the_approval_box(browser):
    ctx, page, _, _ = _open(browser, "/consent", _ok({"consents": [], "types": []}))
    try:
        assert not page.is_visible("#oidc-overlay")
        assert not page.is_visible("#oidc-app-name")
    finally:
        ctx.close()


def test_fga_offline_leaves_nothing_loading(browser):
    ctx, page, _, _ = _open(browser, "/fga", STATES["offline"])
    try:
        page.wait_for_timeout(800)
        stuck = page.evaluate("""() => [...document.querySelectorAll('body *')]
            .filter(e => !e.children.length && e.offsetParent !== null && /^Loading/.test(e.textContent.trim()))
            .map(e => e.parentElement.id + ': ' + e.textContent.trim())""")
        assert not stuck, stuck
    finally:
        ctx.close()


def test_admin_tables_fit_a_phone(browser):
    user = {"id": "u1", "email": "someone.with.a.long.address@example.com", "display_name": "Someone Long-Named",
            "is_active": True, "mfa_enabled": True, "created_at": "2026-01-01T00:00:00Z"}
    ctx, page, _, _ = _open(browser, "/admin", _ok({"items": [user] * 3, "sessions": [], "flows": []}))
    try:
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(300)
        assert page.is_visible("table.tbl")
        width = page.evaluate("() => document.documentElement.scrollWidth")
        assert width <= 390, f"/admin is {width}px wide on a 390px phone"
    finally:
        ctx.close()

# ---- click-flow against the real app ------------------------------------------------

ADMIN_EMAIL = os.environ.get("BASTION_UI_ADMIN_EMAIL", "admin@example.com")
# Throwaway database, never a real credential.
ADMIN_PASSWORD = os.environ.get("BASTION_UI_ADMIN_PASSWORD", "Synthetic-ui-flow-" + "x" * 8)
ADMIN_PAGES = ["/admin", "/users-ui", "/sessions", "/audit", "/roles", "/flows",
               "/channels", "/system", "/api-keys", "/apps", "/webhooks", "/teams"]


@pytest.fixture(scope="module")
def server():
    if os.environ.get("BASTION_UI_BASE_URL"):
        yield os.environ["BASTION_UI_BASE_URL"].rstrip("/")
        return
    folder = tempfile.mkdtemp(prefix="bastionary-ui-")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, BASTION_DEBUG="true",
               BASTION_DATABASE_URL=f"sqlite+aiosqlite:///{folder}/ui.db",
               BASTION_SUPERADMIN_EMAIL=ADMIN_EMAIL,
               BASTION_SUPERADMIN_PASSWORD=ADMIN_PASSWORD)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    base = f"http://127.0.0.1:{port}"
    with open(pathlib.Path(folder) / "server.log", "wb") as log:
        proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--port", str(port),
                                 "--log-level", "warning"], cwd=str(APP), env=env,
                                stdout=log, stderr=log, creationflags=flags)
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen(base + "/health", timeout=1)
                    break
                except OSError:
                    time.sleep(0.5)
            else:
                pytest.fail("the app did not start")
            yield base
        finally:
            proc.terminate()
            proc.wait(15)
    shutil.rmtree(folder, ignore_errors=True)


def _settle(page, inflight, quiet=0.5, limit=30.0):
    """Wait until the page has loaded and its own requests have finished.

    Playwright's "networkidle" needs 500 ms with no connection at all and
    times out on a busy machine even when every request has answered; this
    waits only for the requests the page itself started.
    """
    page.wait_for_load_state("load", timeout=int(limit * 1000))
    deadline, calm = time.time() + limit, None
    while time.time() < deadline:
        if inflight:
            calm = None
        elif calm is None:
            calm = time.time()
        elif time.time() - calm >= quiet:
            return
        page.wait_for_timeout(100)
    raise AssertionError(f"{page.url}: requests still open after {limit:.0f}s: "
                         f"{sorted(r.url for r in inflight)[:5]}")


def test_sign_in_and_click_through_admin_pages(browser, server):
    ctx = browser.new_context()
    page = ctx.new_page()
    errors, failures = [], []
    page.on("pageerror", lambda e: errors.append(f"{page.url}: {str(e)[:160]}"))
    page.on("response", lambda r: r.status >= 500 and failures.append(f"{r.status} {r.url}"))
    inflight = set()
    page.on("request", lambda r: inflight.add(r))
    page.on("requestfinished", lambda r: inflight.discard(r))
    page.on("requestfailed", lambda r: inflight.discard(r))
    try:
        page.goto(server + "/login", wait_until="domcontentloaded")
        page.fill("#li-email", ADMIN_EMAIL)
        page.fill("#li-password", ADMIN_PASSWORD)
        page.click("#li-submit")
        page.wait_for_function("() => !!sessionStorage.getItem('bastionary_token')", timeout=30000)
        page.wait_for_url(lambda u: "/login" not in u, timeout=10000)
        for path in ADMIN_PAGES:
            page.goto(server + path, wait_until="domcontentloaded")
            _settle(page, inflight)
            text = page.inner_text("body")
            assert "/login" not in page.url, f"{path} sent a signed-in admin to sign in"
            assert "[object Object]" not in text, path
            assert "You do not have permission" not in text, path
            assert "Failed to fetch" not in text, path
        for path in [p for p, _ in PAGES if p not in ADMIN_PAGES and p not in ("/logout",)]:
            page.goto(server + path, wait_until="domcontentloaded")
            _settle(page, inflight)
            text = page.inner_text("body")
            assert "[object Object]" not in text, path
            assert "Failed to fetch" not in text, path
        assert not errors, errors
        assert not failures, failures
    finally:
        ctx.close()
