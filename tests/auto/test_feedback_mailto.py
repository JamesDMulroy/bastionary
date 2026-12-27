"""The feedback notice's mailto link cannot carry extra mail fields."""
from types import SimpleNamespace

from services import feedback


async def test_contact_mailto_is_url_encoded(monkeypatch):
    monkeypatch.setattr(
        feedback, "get_settings",
        lambda: SimpleNamespace(feedback_notify_email="admin@example.com"),
    )
    sent = {}

    def fake_send(**kw):
        sent.update(kw)

    row = SimpleNamespace(
        message="hello", product_slug="driftpane", kind="bug", rating=None,
        app_version="1.0", id="f1",
        contact_email="a?cc=evil@example.com&body=x@example.com",
    )
    await feedback._send_notice(row, None, send_email=fake_send)
    href = sent["html"].split('href="', 1)[1].split('"', 1)[0]
    assert href.startswith("mailto:")
    assert "?" not in href and "&" not in href.replace("&amp;", "")
    assert "%3F" in href and "%26" in href
