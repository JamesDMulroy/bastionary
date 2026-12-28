"""The RFC 8628 device flow has an approval page on this app, and sign-in returns to it safely."""
import ast
import re
from pathlib import Path
from types import SimpleNamespace

APP = Path(__file__).resolve().parents[2] / "app"
HOSTED = APP / "hosted"


def _page(stem):
    """A hosted page as served: its HTML plus the script it loads from /static/hosted."""
    js = APP / "static" / "hosted" / f"{stem}.js"
    return (HOSTED / f"{stem}.html").read_text(encoding="utf-8") + (js.read_text(encoding="utf-8") if js.exists() else "")


def _main_value(name):
    tree = ast.parse((APP / "main.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        target = getattr(node, "target", None) or (node.targets[0] if isinstance(node, ast.Assign) else None)
        if getattr(target, "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} not found in app/main.py")


def _next_path_regex():
    text = _page("login")
    m = re.search(r"return /(.+)/\.test\(n\) \? n : '/account';", text)
    assert m, "nextPath() not found in login.html"
    return re.compile(m.group(1))


def test_device_route_is_served_and_never_cached():
    assert ("/device", "device.html") in _main_value("_UI_PAGES")
    assert "/device" in _main_value("_NO_STORE_PAGES")


def test_device_page_reads_the_api_envelope_and_builds_no_markup_from_data():
    text = _page("device")
    assert "j.ok" in text and "j.success" not in text
    for path in ("/device/verify", "/device/approve", "/device/deny"):
        assert path in text
    assert "innerHTML" not in text and "onclick=" not in text
    assert "/login?next=" in text


def test_login_next_accepts_only_same_origin_paths():
    rx = _next_path_regex()
    for good in ("/device?code=ABCD-EFGH", "/account", "/"):
        assert rx.match(good), good
    for bad in ("//evil.example", "/\\evil.example", "https://evil.example", "javascript:alert(1)",
                "/a\nb", "", "device"):
        assert not rx.match(bad), bad
    text = _page("login")
    assert "window.location.href = '/account'" not in text
    assert text.count("window.location.href = nextPath();") == 3  # password, MFA code, passkey


async def test_verification_uri_points_at_this_app(monkeypatch):
    from services import device_auth

    import config

    settings = SimpleNamespace(app_url="https://app.example.test/",
                               cors_origins=["https://marketing.example.test"])
    monkeypatch.setattr(config, "get_settings", lambda: settings)

    class FakeDb:
        def add(self, _row):
            pass

        async def flush(self):
            pass

    grant = await device_auth.create_device_authorization(FakeDb(), "cli")
    assert grant["verification_uri"] == "https://app.example.test/device"
    assert grant["verification_uri_complete"].startswith("https://app.example.test/device?")
