"""Optional licence sales, launch offer and in-app feedback (docs/LICENCE-SALES.md)."""

import base64
import hashlib
import hmac
import json
import time
from datetime import timedelta
from types import SimpleNamespace

import commands.sales  # noqa: F401 - registers the commands
import models  # noqa: F401 - registers every table
import pytest
from commands.registry import registry
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from middleware.command_rate_limiter import get_command_limit
from models.app import App
from models.download_entitlement import DownloadEntitlement
from models.feedback import Feedback
from models.license import License
from models.product import Product
from sales import SalesError, checkout, downloads, fulfilment, launch_offer, recovery, stripe_api, tokens
from sales.routes import page_router, webhook_router
from services import feedback as feedback_svc
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from config import get_settings

SECRET = "whsec_test_secret"


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


@pytest.fixture
def signing_key(tmp_path):
    key = Ed25519PrivateKey.generate()
    raw = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                            serialization.NoEncryption())
    path = tmp_path / "signing.key"
    path.write_text(base64.b64encode(raw).decode())
    return key, str(path)


@pytest.fixture
def sales(monkeypatch, signing_key):
    s = get_settings()
    products = {
        "widget": {
            "site_origin": "https://widget.example",
            "stripe_price_id": "price_123",
            "max_activations": 2,
            "app_token_signing_key_file": signing_key[1],
            "hosted_return": {"display_name": "Widget", "support_email": "help@widget.example"},
            "launch_offer": {"limit": 2},
        },
    }
    monkeypatch.setattr(s, "sales_enabled", True)
    monkeypatch.setattr(s, "sales_products", products)
    monkeypatch.setattr(s, "stripe_webhook_secret", SECRET)
    monkeypatch.setattr(s, "stripe_secret_key", "sk_test_dummy")
    monkeypatch.setattr(s, "app_url", "https://id.example")
    monkeypatch.setattr(s, "feedback_notify_email", "")
    return products


@pytest.fixture
def mail(monkeypatch):
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return SimpleNamespace(success=True, provider="test")

    monkeypatch.setattr(fulfilment, "send_email", fake_send)
    return sent


async def make_product(db, slug="widget"):
    app = App(name=slug.title(), slug=slug, description="", redirect_urls=[])
    db.add(app)
    await db.flush()
    product = Product(app_id=app.id, name=slug.title(), slug=slug, is_active=True)
    db.add(product)
    await db.flush()
    return product


def signed(payload: bytes, ts: int | None = None, secret: str = SECRET) -> str:
    ts = int(time.time()) if ts is None else ts
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def paid_session(sid="cs_1", email="Buyer@Example.com", slug="widget"):
    return {"id": sid, "mode": "payment", "status": "complete", "payment_status": "paid", "livemode": False,
            "customer_details": {"email": email}, "metadata": {"product_slug": slug}}


# --- webhook signature ------------------------------------------------------

def test_webhook_signature_good_bad_stale(sales):
    body = b'{"type":"x"}'
    assert stripe_api.verify_webhook(body, signed(body)) == {"type": "x"}
    for header in (signed(body, secret="other"), "", "t=abc,v1=00", signed(body, ts=int(time.time()) - 301)):
        with pytest.raises(SalesError) as exc:
            stripe_api.verify_webhook(body, header)
        assert exc.value.code == "INVALID_SIGNATURE"


def test_webhook_needs_secret(sales, monkeypatch):
    monkeypatch.setattr(get_settings(), "stripe_webhook_secret", "")
    with pytest.raises(SalesError) as exc:
        stripe_api.verify_webhook(b"{}", "t=1,v1=0")
    assert exc.value.code == "SALES_UNAVAILABLE"


# --- paths and checkout -----------------------------------------------------

@pytest.mark.parametrize("bad", ["//evil.example", "/a/../b", "/./x", "/a b", "https://x", "/a?b=1", "/.."])
def test_checked_path_rejects(bad):
    with pytest.raises(SalesError):
        checkout.checked_path(bad, "p")


def test_checked_path_accepts():
    assert checkout.checked_path(None, "p") == "/"
    assert checkout.checked_path("/download", "p") == "/download"


async def test_guest_checkout_site_and_hosted(db, sales, monkeypatch):
    await make_product(db)
    calls = []

    async def fake_create(params):
        calls.append(params)
        return {"url": "https://checkout.stripe.com/c/pay/cs_1"}

    monkeypatch.setattr(stripe_api, "create_checkout_session", fake_create)
    out = await checkout.create_guest_session(db, product_slug="widget", success_path="/download",
                                              cancel_path="/pricing")
    assert out == {"checkout_url": "https://checkout.stripe.com/c/pay/cs_1"}
    assert calls[0]["success_url"] == "https://widget.example/download?session_id={CHECKOUT_SESSION_ID}"
    assert calls[0]["cancel_url"] == "https://widget.example/pricing"
    assert calls[0]["line_items"] == [{"price": "price_123", "quantity": 1}]

    await checkout.create_guest_session(db, product_slug="widget", success_mode="hosted",
                                        success_path="//ignored", cancel_path="/")
    assert calls[1]["success_url"] == "https://id.example/thanks?session_id={CHECKOUT_SESSION_ID}"


async def test_guest_checkout_rejects_foreign_url(db, sales, monkeypatch):
    await make_product(db)

    async def fake_create(params):
        return {"url": "https://evil.example/pay"}

    monkeypatch.setattr(stripe_api, "create_checkout_session", fake_create)
    with pytest.raises(SalesError) as exc:
        await checkout.create_guest_session(db, product_slug="widget")
    assert exc.value.code == "PAYMENT_PROVIDER_ERROR"


async def test_sales_disabled(db, sales, monkeypatch):
    monkeypatch.setattr(get_settings(), "sales_enabled", False)
    await make_product(db)
    with pytest.raises(SalesError) as exc:
        await checkout.create_guest_session(db, product_slug="widget")
    assert exc.value.code == "SALES_DISABLED"
    assert (await launch_offer.offer_status(db, product_slug="widget"))["open"] is False


async def test_unknown_product_not_sold(db, sales):
    with pytest.raises(SalesError) as exc:
        await checkout.create_guest_session(db, product_slug="nope")
    assert exc.value.status in (404, 503)


# --- fulfilment -------------------------------------------------------------

async def test_fulfil_is_idempotent(db, sales, mail):
    await make_product(db)
    assert await fulfilment.fulfil_checkout(db, paid_session()) == "issued"
    assert await fulfilment.fulfil_checkout(db, paid_session()) == "duplicate"
    assert len(mail) == 1 and mail[0]["to"] == "buyer@example.com"
    assert mail[0]["reply_to"] is None  # no mail_from: never a cross-domain Reply-To
    assert "help@widget.example" in mail[0]["text"]
    lic = (await db.execute(select(License))).scalar_one()
    assert lic.max_activations == 2 and lic.key in mail[0]["text"]


async def test_fulfil_unpaid_and_foreign(db, sales, mail):
    await make_product(db)
    unpaid = paid_session() | {"payment_status": "unpaid"}
    assert await fulfilment.fulfil_checkout(db, unpaid) == "unpaid"
    assert await fulfilment.fulfil_checkout(db, {"id": "cs_x"}) == "ignored"
    assert await fulfilment.fulfil_checkout(db, paid_session(slug="other")) == "ignored"
    assert mail == []


async def test_fulfil_email_failure_raises(db, sales, monkeypatch):
    await make_product(db)

    async def failing(**kw):
        return SimpleNamespace(success=False, provider="test")

    monkeypatch.setattr(fulfilment, "send_email", failing)
    with pytest.raises(SalesError) as exc:
        await fulfilment.fulfil_checkout(db, paid_session())
    assert exc.value.code == "EMAIL_FAILED"


# --- offline app tokens -----------------------------------------------------

def _decode(token: str):
    body, sig = token.split(".")
    pad = lambda s: s + "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(pad(body)), base64.urlsafe_b64decode(pad(sig))


async def test_activate_app_token_and_device_limit(db, sales, mail, signing_key):
    await make_product(db)
    await fulfilment.fulfil_checkout(db, paid_session())
    key = (await db.execute(select(License.key))).scalar_one()

    out = await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-aaaa")
    body, sig = _decode(out["token"])
    signing_key[0].public_key().verify(sig, body)  # raises if the signature is wrong
    payload = json.loads(body)
    assert payload["product"] == "widget"
    assert payload["issued_to_hash"] == hashlib.sha256(b"machine-aaaa").hexdigest()
    assert payload["expiry"] is None

    await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-bbbb")
    with pytest.raises(SalesError) as exc:
        await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-cccc")
    assert exc.value.code == "DEVICE_LIMIT"

    machines = await tokens.my_machines(db, license_key=key)
    assert machines["activation_count"] == 2 and len(machines["machines"]) == 2


async def test_activate_app_wrong_product(db, sales, mail):
    await make_product(db)
    await make_product(db, "other")
    sales["other"] = {"app_token_signing_key_file": sales["widget"]["app_token_signing_key_file"]}
    await fulfilment.fulfil_checkout(db, paid_session())
    key = (await db.execute(select(License.key))).scalar_one()
    from utils.errors import ValidationError

    with pytest.raises(ValidationError, match="not for this product"):
        await tokens.activate_app(db, license_key=key, product_slug="other", machine_fingerprint="machine-aaaa")


def test_reply_to_only_on_sender_domain():
    same = fulfilment.same_domain_reply_to
    assert same("Widget <licences@widget.example>", "help@widget.example") == "help@widget.example"
    assert same("licences@other.example", "help@widget.example") is None
    assert same(None, "help@widget.example") is None


def test_bad_signing_key(tmp_path):
    bad = tmp_path / "bad.key"
    bad.write_text("not base64!")
    for path in (str(bad), str(tmp_path / "missing.key")):
        with pytest.raises(SalesError) as exc:
            tokens.load_signing_key(path)
        assert exc.value.code == "APP_LICENSE_UNAVAILABLE"


# --- launch offer -----------------------------------------------------------

async def test_launch_offer_cap_and_repeat(db, sales, mail):
    await make_product(db)
    claim = launch_offer.claim_offer
    assert (await launch_offer.offer_status(db, product_slug="widget")) == {"open": True, "remaining": 2}
    r1 = await claim(db, product_slug="widget", email="a@example.com", human=True)
    again = await claim(db, product_slug="widget", email="A@example.com", human=True)
    assert r1 == again == launch_offer.CLAIM_RESPONSE
    assert len(mail) == 1 and "free" in mail[0]["text"]
    await claim(db, product_slug="widget", email="b@example.com", human=True)
    assert (await launch_offer.offer_status(db, product_slug="widget")) == {"open": False, "remaining": 0}
    with pytest.raises(SalesError) as exc:
        await claim(db, product_slug="widget", email="c@example.com", human=True)
    assert exc.value.code == "OFFER_ENDED"
    tiers = (await db.execute(select(License.tier))).scalars().all()
    assert tiers == [launch_offer.TIER, launch_offer.TIER]


async def test_launch_offer_trap_and_human(db, sales, mail):
    await make_product(db)
    out = await launch_offer.claim_offer(db, product_slug="widget", email="bot@example.com",
                                         human=True, website="http://spam")
    assert out == launch_offer.CLAIM_RESPONSE and mail == []
    with pytest.raises(SalesError) as exc:
        await launch_offer.claim_offer(db, product_slug="widget", email="x@example.com")
    assert exc.value.code == "VALIDATION_ERROR"
    assert (await db.execute(select(func.count(License.id)))).scalar() == 0


async def test_launch_offer_not_configured(db, sales):
    sales["widget"].pop("launch_offer")
    await make_product(db)
    assert (await launch_offer.offer_status(db, product_slug="widget"))["open"] is False
    with pytest.raises(SalesError) as exc:
        await launch_offer.claim_offer(db, product_slug="widget", email="a@example.com", human=True)
    assert exc.value.code == "OFFER_NOT_AVAILABLE"


# --- feedback ---------------------------------------------------------------

async def test_feedback_submit_and_list(db, sales):
    await make_product(db)
    notices = []
    out = await feedback_svc.submit_feedback(
        db, product_slug="widget", kind="issue", message="it broke with key KEY-123",
        license_key="KEY-123", client_ip="203.0.113.9", send_email=lambda **kw: notices.append(kw))
    assert out["received"] is True and "launch_offer" in out
    row = (await db.execute(select(Feedback))).scalar_one()
    assert row.key_hash == hashlib.sha256(b"KEY-123").hexdigest()
    assert row.ip_hash and "203.0.113.9" not in row.ip_hash
    assert notices == []  # no notify address set
    listed = await feedback_svc.list_feedback(db, product_slug="widget")
    assert [i["id"] for i in listed["items"]] == [row.id]


async def test_feedback_notice_redacts_key(db, sales, monkeypatch):
    monkeypatch.setattr(get_settings(), "feedback_notify_email", "ops@example.com")
    await make_product(db)
    notices = []
    await feedback_svc.submit_feedback(db, product_slug="widget", kind="survey", rating=5,
                                       message="love it KEY-9", license_key="KEY-9",
                                       send_email=lambda **kw: notices.append(kw))
    assert len(notices) == 1 and "KEY-9" not in notices[0]["text"]


async def test_feedback_rejects_unknown_product_and_kind(db, sales):
    await make_product(db)
    got = await feedback_svc.submit_feedback(db, product_slug="nope", kind="issue", message="x")
    assert got["received"] is True  # same answer as a real product: slugs stay private
    assert (await db.scalar(select(func.count(Feedback.id)))) == 0
    with pytest.raises(feedback_svc.FeedbackError):
        await feedback_svc.submit_feedback(db, product_slug="widget", kind="rant", message="x")


# --- wiring -----------------------------------------------------------------

def test_commands_registered_with_limits():
    expected = {
        "CHECKOUT.CREATE_GUEST_SESSION": False, "LICENSE.ACTIVATE_APP": False,
        "LICENSE.MY_MACHINES": False, "LAUNCH_OFFER.STATUS": False,
        "LICENSE.CLAIM_LAUNCH_OFFER": False, "FEEDBACK.SUBMIT": False, "FEEDBACK.LIST": True,
        "CHECKOUT.CLAIM_ENTITLEMENT": False, "DOWNLOAD.CLAIM_WITH_LICENSE": False,
        "DOWNLOAD.GET_URL": False, "LICENSE.RECOVER": False,
    }
    for code, needs_auth in expected.items():
        cmd = registry.get(code)
        assert cmd is not None, code
        assert cmd.auth_required is needs_auth, code
    assert registry.get("FEEDBACK.LIST").permissions == ["sys.admin"]
    assert get_command_limit("LICENSE.CLAIM_LAUNCH_OFFER") == (5, 600)
    assert get_command_limit("FEEDBACK.SUBMIT") == (10, 3600)
    assert get_command_limit("CHECKOUT.CREATE_GUEST_SESSION") == (5, 60)
    assert get_command_limit("DOWNLOAD.GET_URL") == (10, 60)
    assert get_command_limit("LICENSE.DEACTIVATE") == (5, 60)
    assert registry.get("DOWNLOAD.GET_URL").inject_client_ip is True


async def _client(db):
    app = FastAPI()
    app.include_router(webhook_router, prefix="/api")
    app.include_router(page_router)

    async def _db():
        yield db

    app.dependency_overrides[get_db] = _db
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://t")


async def test_routes_404_when_disabled(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "sales_enabled", False)
    async with await _client(db) as c:
        assert (await c.post("/api/webhook/stripe", content=b"{}")).status_code == 404
        assert (await c.get("/thanks?session_id=cs_1")).status_code == 404


async def test_webhook_route_issues_licence(db, sales, mail):
    await make_product(db)
    event = json.dumps({"type": "checkout.session.completed", "data": {"object": paid_session()}}).encode()
    async with await _client(db) as c:
        bad = await c.post("/api/webhook/stripe", content=event, headers={"stripe-signature": "t=1,v1=0"})
        assert bad.status_code == 400
        ok = await c.post("/api/webhook/stripe", content=event, headers={"stripe-signature": signed(event)})
        assert ok.status_code == 200
    assert len(mail) == 1


def test_single_alembic_head():
    import pathlib
    import re
    versions = pathlib.Path(__file__).resolve().parents[1] / "app" / "alembic" / "versions"
    revs, downs = set(), set()
    for f in versions.glob("*.py"):
        text = f.read_text(encoding="utf-8")
        rev = re.search(r'^revision[^=]*=\s*["\']([^"\']+)', text, re.MULTILINE)
        if rev:
            revs.add(rev.group(1))
        for d in re.findall(r'^down_revision[^=]*=\s*(.+)$', text, re.MULTILINE):
            downs.update(re.findall(r'["\']([^"\']+)["\']', d))
    heads = revs - downs
    assert len(heads) == 1, f"expected one Alembic head, got {sorted(heads)}"


# --- downloads after purchase (FaultHawk site flow) --------------------------

SID = "cs_test_" + "a" * 24


async def _bought(db, mail):
    product = await make_product(db)
    product.version, product.download_filename = "1.2.3", "widget-setup.exe"
    assert await fulfilment.fulfil_checkout(db, paid_session(sid=SID)) == "issued"
    return product


async def test_claim_pending_then_token(db, sales, mail):
    await make_product(db)
    assert await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID) ==         {"ok": False, "error": "pending"}
    assert await fulfilment.fulfil_checkout(db, paid_session(sid=SID)) == "issued"
    row = (await db.execute(select(DownloadEntitlement))).scalar_one()
    assert row.checkout_session_id == SID and row.product_slug == "widget"
    got = await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID)
    assert got["ok"] is True and len(got["entitlement_token"]) == 43
    assert row.token_hash != got["entitlement_token"]  # only the hash is stored
    other = await downloads.claim_entitlement(db, product_id="other", checkout_session_id=SID)
    assert other == {"ok": False, "error": "pending"}


@pytest.mark.parametrize("sid", ["cs_1", "nope", "cs_live_short", "cs_test_" + "a" * 24 + "!"])
async def test_claim_rejects_bad_session_id(db, sales, sid):
    with pytest.raises(SalesError) as exc:
        await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=sid)
    assert exc.value.status == 400


async def test_download_url_and_replay_limit(db, sales, mail):
    await _bought(db, mail)
    token = (await downloads.claim_entitlement(db, product_id="widget",
                                               checkout_session_id=SID))["entitlement_token"]
    for _ in range(downloads.MAX_REDEMPTIONS):
        got = await downloads.get_download_url(db, product_id="widget", platform="windows",
                                               entitlement_token=token, ip_address="203.0.113.9")
        assert got["url"].startswith("https://id.example/api/downloads/serve/")
        assert got["expires_in"] <= 300 and got["version"] == "1.2.3"
        assert got["filename"] == "widget-setup.exe"
    with pytest.raises(SalesError) as exc:
        await downloads.get_download_url(db, product_id="widget", platform="windows",
                                         entitlement_token=token)
    assert exc.value.code == "ENTITLEMENT_REPLAYED"


async def test_download_url_rejects(db, sales, mail):
    await _bought(db, mail)
    token = (await downloads.claim_entitlement(db, product_id="widget",
                                               checkout_session_id=SID))["entitlement_token"]
    cases = [({"platform": "amiga"}, 400), ({"product_id": "other"}, 401),
             ({"entitlement_token": "x" * 43}, 401), ({"entitlement_token": "short"}, 401)]
    for override, status in cases:
        kw = {"product_id": "widget", "platform": "windows", "entitlement_token": token} | override
        with pytest.raises(SalesError) as exc:
            await downloads.get_download_url(db, **kw)
        assert exc.value.status == status, override
    row = (await db.execute(select(DownloadEntitlement))).scalar_one()
    assert row.redemption_count == 0  # failures spend nothing


async def test_download_expired_and_revoked(db, sales, mail):
    await _bought(db, mail)
    token = (await downloads.claim_entitlement(db, product_id="widget",
                                               checkout_session_id=SID))["entitlement_token"]
    lic = (await db.execute(select(License))).scalar_one()
    lic.status = "revoked"
    with pytest.raises(SalesError) as exc:
        await downloads.get_download_url(db, product_id="widget", platform="windows",
                                         entitlement_token=token)
    assert exc.value.code == "LICENSE_INACTIVE"
    with pytest.raises(SalesError):
        await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID)
    lic.status = "active"
    row = (await db.execute(select(DownloadEntitlement))).scalar_one()
    row.expires_at = downloads._now() - downloads.TOKEN_TTL
    with pytest.raises(SalesError) as exc:
        await downloads.get_download_url(db, product_id="widget", platform="windows",
                                         entitlement_token=token)
    assert exc.value.code == "ENTITLEMENT_EXPIRED"


async def test_claim_with_licence_key(db, sales, mail):
    await _bought(db, mail)
    key = (await db.execute(select(License))).scalar_one().key
    got = await downloads.claim_with_license(db, product_id="widget", license_key=key.lower())
    assert got["ok"] is True
    url = await downloads.get_download_url(db, product_id="widget", platform="windows",
                                           entitlement_token=got["entitlement_token"])
    assert url["url"].startswith("https://id.example/")
    for bad in ("AAAA-BBBB-CCCC-DDDD", "junk", ""):
        with pytest.raises(SalesError) as exc:
            await downloads.claim_with_license(db, product_id="widget", license_key=bad)
        assert exc.value.code == "LICENSE_INVALID"
    with pytest.raises(SalesError) as exc:
        await downloads.claim_with_license(db, product_id="other", license_key=key)
    assert exc.value.code == "LICENSE_INVALID"


# --- hardening from the security review --------------------------------------

async def test_fulfil_refuses_wrong_mode_and_free(db, sales, mail, monkeypatch):
    await make_product(db)
    assert await fulfilment.fulfil_checkout(db, paid_session() | {"livemode": True}) == "ignored"
    free = paid_session(sid="cs_2") | {"payment_status": "no_payment_required"}
    assert await fulfilment.fulfil_checkout(db, free) == "unpaid"
    sales["widget"]["allow_free_checkout"] = True
    assert await fulfilment.fulfil_checkout(db, free) == "issued"
    assert len(mail) == 1


def test_webhook_timestamp_must_be_ascii(sales):
    payload = b"{}"
    header = signed(payload).replace("t=", "t=١", 1)  # Arabic-Indic digit one
    with pytest.raises(SalesError):
        stripe_api.verify_webhook(payload, header)


async def test_feedback_scrubs_pasted_key(db, sales):
    await make_product(db)
    await feedback_svc.submit_feedback(db, product_slug="widget", kind="issue",
                                       message="my key WID-AB12-CD34-EF56 fails")
    row = (await db.execute(select(Feedback))).scalar_one()
    assert "AB12" not in row.message and "[licence key removed]" in row.message


async def test_webhook_rejects_declared_oversize(db, sales):
    async with await _client(db) as c:
        r = await c.post("/api/webhook/stripe", content=b"{}",
                         headers={"content-length": str(10 ** 7), "stripe-signature": "t=1,v1=x"})
    assert r.status_code == 413


async def test_route_csp_is_kept():
    from fastapi.responses import PlainTextResponse
    from middleware.security_headers import SecurityHeadersMiddleware
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/own")
    async def own():
        return PlainTextResponse("x", headers={"Content-Security-Policy": "default-src 'none'; img-src data:"})

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        r = await c.get("/own")
    assert r.headers["content-security-policy"] == "default-src 'none'; img-src data:"


async def test_checkout_entitlement_clock_and_single_claim(db, sales, mail):
    await _bought(db, mail)
    row = (await db.execute(select(DownloadEntitlement))).scalar_one()
    assert row.expires_at is not None and row.token_hash is None  # clock starts at sale
    first = await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID)
    assert abs(first["expires_at"] - int(time.time()) - 86400) < 120  # UTC, not local time
    with pytest.raises(SalesError) as exc:
        await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID)
    assert exc.value.code == "ENTITLEMENT_CLAIMED"
    await downloads.get_download_url(db, product_id="widget", platform="windows",
                                     entitlement_token=first["entitlement_token"])  # still works


async def test_unclaimed_checkout_expires(db, sales, mail):
    await _bought(db, mail)
    row = (await db.execute(select(DownloadEntitlement))).scalar_one()
    row.expires_at = downloads._now() - timedelta(seconds=1)
    with pytest.raises(SalesError) as exc:
        await downloads.claim_entitlement(db, product_id="widget", checkout_session_id=SID)
    assert exc.value.code == "ENTITLEMENT_EXPIRED"


async def test_licence_claim_refuses_inactive_product(db, sales, mail):
    product = await _bought(db, mail)
    key = (await db.execute(select(License))).scalar_one().key
    product.is_active = False
    with pytest.raises(SalesError) as exc:
        await downloads.claim_with_license(db, product_id="widget", license_key=key)
    assert exc.value.code == "LICENSE_INVALID"


async def test_fulfil_fails_closed_without_key(db, sales, mail, monkeypatch):
    await make_product(db)
    monkeypatch.setattr(fulfilment, "get_settings",
                        lambda: SimpleNamespace(stripe_secret_key=""))
    assert await fulfilment.fulfil_checkout(db, paid_session()) == "ignored"
    assert mail == []


async def test_webhook_rejects_chunked_oversize(db, sales):
    async def body():
        for _ in range(40):
            yield b"x" * 8192  # 320 KB, no Content-Length

    async with await _client(db) as c:
        r = await c.post("/api/webhook/stripe", content=body(),
                         headers={"stripe-signature": "t=1,v1=x"})
    assert r.status_code == 413


@pytest.mark.parametrize("text", ["WID AB12 CD34 EF56", "wid-ab12-cd34-ef56", "WIDAB12CD34EF56",
                                  "WID–AB12–CD34–EF56"])
async def test_feedback_scrubs_key_variants(db, sales, text):
    await make_product(db)
    await feedback_svc.submit_feedback(db, product_slug="widget", kind="issue",
                                       message=f"key {text} and I have some more good news")
    msg = (await db.execute(select(Feedback))).scalar_one().message
    assert "12" not in msg and msg.endswith("I have some more good news")


# --- the real HTTP request to Stripe (not mocked at _call) ---------------------

async def test_stripe_call_sends_form_body(monkeypatch):
    from urllib.parse import parse_qs

    import httpx
    from sales import stripe_api

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["ctype"] = request.headers.get("content-type")
        seen["form"] = parse_qs(request.content.decode())
        return httpx.Response(200, json={"url": "https://checkout.stripe.com/c/pay/x"})

    real = httpx.AsyncClient
    monkeypatch.setattr(stripe_api.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(stripe_api, "_key", lambda: "rk_test_x")
    out = await stripe_api.create_checkout_session({
        "mode": "payment", "line_items": [{"price": "price_1", "quantity": 1}],
        "allow_promotion_codes": True, "metadata": {"product_slug": "zoneity"},
    })
    assert out["url"].startswith("https://checkout.stripe.com/")
    assert seen["method"] == "POST"
    assert seen["ctype"] == "application/x-www-form-urlencoded"
    assert seen["form"]["line_items[0][price]"] == ["price_1"]
    assert seen["form"]["allow_promotion_codes"] == ["true"]
    assert seen["form"]["metadata[product_slug]"] == ["zoneity"]


# --- refunds ----------------------------------------------------------------

from sales import refunds


def _refund(monkeypatch, sessions, refunded=True):
    async def ids(pi):
        assert pi == "pi_1"
        return sessions
    monkeypatch.setattr(stripe_api, "checkout_session_ids_for_payment", ids)
    return {"id": "ch_1", "payment_intent": "pi_1", "refunded": refunded}


async def test_full_refund_revokes_every_licence_of_the_payment(db, sales, mail, monkeypatch):
    await make_product(db)
    for sid in ("cs_a", "cs_b"):
        assert await fulfilment.fulfil_checkout(db, paid_session(sid=sid)) == "issued"
    charge = _refund(monkeypatch, ["cs_a", "cs_b"])
    assert await refunds.revoke_refunded(db, charge) == "revoked:2"
    licences = (await db.execute(select(License))).scalars().all()
    assert {(l.status, l.metadata_json["revoke_reason"]) for l in licences} == {("revoked", "refunded")}
    assert await refunds.revoke_refunded(db, charge) == "revoked:0"  # repeat event does nothing
    assert await fulfilment.fulfil_checkout(db, paid_session(sid="cs_a")) == "duplicate"
    assert all(l.status == "revoked" for l in (await db.execute(select(License))).scalars())


async def test_partial_or_foreign_refund_keeps_licence(db, sales, mail, monkeypatch):
    await make_product(db)
    assert await fulfilment.fulfil_checkout(db, paid_session(sid="cs_a")) == "issued"
    assert await refunds.revoke_refunded(db, _refund(monkeypatch, ["cs_a"], refunded=False)) == "partial"
    assert await refunds.revoke_refunded(db, _refund(monkeypatch, [])) == "ignored"
    assert await refunds.revoke_refunded(db, _refund(monkeypatch, ["cs_other"])) == "ignored"
    assert (await db.execute(select(License))).scalar_one().status == "active"


async def test_webhook_route_revokes_on_refund(db, sales, mail, monkeypatch):
    await make_product(db)
    assert await fulfilment.fulfil_checkout(db, paid_session(sid="cs_a")) == "issued"
    event = json.dumps({"type": "charge.refunded",
                        "data": {"object": _refund(monkeypatch, ["cs_a"])}}).encode()
    async with await _client(db) as c:
        ok = await c.post("/api/webhook/stripe", content=event, headers={"stripe-signature": signed(event)})
        assert ok.status_code == 200
    assert (await db.execute(select(License))).scalar_one().status == "revoked"


async def test_session_lookup_rejects_bad_payment_intent():
    with pytest.raises(SalesError):
        await stripe_api.checkout_session_ids_for_payment("pi_1&limit=1")


# --- licence recovery ---

@pytest.fixture
def recovery_mail_box(monkeypatch):
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return SimpleNamespace(success=True, provider="test")

    monkeypatch.setattr(recovery, "send_email", fake_send)
    return sent


async def test_recover_mails_only_active_keys_with_same_answer(db, sales, mail, recovery_mail_box):
    product = await make_product(db)
    await fulfilment.deliver_licence(db, product, sales["widget"], "buyer@example.com", tier="standard",
                                     metadata={})
    old = await fulfilment.deliver_licence(db, product, sales["widget"], "buyer@example.com", tier="standard",
                                           metadata={})
    lic = await db.get(License, old)
    lic.status, lic.revoked_at = "revoked", recovery._now()
    await db.commit()
    known = await recovery.recover_licences(db, email=" Buyer@Example.com ", product_slug="widget",
                                            client_ip="1.2.3.4")
    unknown = await recovery.recover_licences(db, email="nobody@example.com", product_slug="widget",
                                              client_ip="1.2.3.4")
    assert known == unknown == recovery.RESPONSE
    assert len(recovery_mail_box) == 1
    sent = recovery_mail_box[0]
    assert sent["to"] == "buyer@example.com" and lic.key not in sent["text"]
    assert sent["text"].count("    ") == 1 and "help@widget.example" in sent["text"]


async def test_recover_rate_limit_per_email_and_ip(db, sales, mail, recovery_mail_box):
    product = await make_product(db)
    await fulfilment.deliver_licence(db, product, sales["widget"], "buyer@example.com", tier="standard",
                                     metadata={})
    for i in range(5):
        assert await recovery.recover_licences(db, email="buyer@example.com", product_slug="widget",
                                               client_ip=f"10.0.0.{i}") == recovery.RESPONSE
    assert len(recovery_mail_box) == recovery.PER_EMAIL_PER_HOUR
    for i in range(12):
        await recovery.recover_licences(db, email=f"x{i}@example.com", product_slug="widget", client_ip="9.9.9.9")
    assert await recovery._over_limit(db, recovery._email_hash("new@example.com"), "9.9.9.9")
    from models.audit import AuditLog
    rows = (await db.execute(select(AuditLog.params).where(AuditLog.command == "LICENSE.RECOVER"))).scalars().all()
    assert rows and all("@" not in json.dumps(p) for p in rows)


async def test_recover_rejects_bad_email_and_unsold_product(db, sales):
    await make_product(db)
    with pytest.raises(SalesError) as bad:
        await recovery.recover_licences(db, email="not-an-email", product_slug="widget")
    assert bad.value.code == "VALIDATION_ERROR"
    with pytest.raises(SalesError) as unsold:
        await recovery.recover_licences(db, email="a@example.com", product_slug="nothing")
    assert unsold.value.code == "SALES_UNAVAILABLE"


def test_recovery_mail_escapes_html():
    _subject, body, _text = recovery.recovery_mail("<b>X</b>", ["K<1>"], "a@b.example")
    assert "<b>" not in body and "&lt;b&gt;" in body and "K&lt;1&gt;" in body
    assert get_command_limit("LICENSE.RECOVER") == (5, 600)


async def test_app_deactivate_without_login_frees_a_device(db, sales, mail):
    """LICENSE.DEACTIVATE is called by apps with no login: the key is the proof."""
    from services.license import deactivate_license
    from utils.errors import ForbiddenError

    await make_product(db)
    await fulfilment.fulfil_checkout(db, paid_session())
    key = (await db.execute(select(License.key))).scalar_one()
    await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-aaaa")
    await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-bbbb")

    out = await deactivate_license(db, key=key, machine_fingerprint="machine-aaaa", requester=None)
    assert out["deactivated"] is True
    # The reply counts active machines, not free slots (it once echoed activations_remaining).
    assert out["activation_count"] == 1
    assert out["tier"] is not None
    machines = await tokens.my_machines(db, license_key=key)
    assert machines["activation_count"] == 1 and len(machines["machines"]) == 1
    # The freed slot can be used again.
    await tokens.activate_app(db, license_key=key, product_slug="widget", machine_fingerprint="machine-cccc")

    stranger = SimpleNamespace(id="someone-else", is_superadmin=False)
    with pytest.raises(ForbiddenError):
        await deactivate_license(db, key=key, machine_fingerprint="machine-bbbb", requester=stranger)
