"""PAYMENT.* commands (merge plan K8): who may do what, and where links may go."""
from types import SimpleNamespace
from typing import ClassVar

import commands.payments  # noqa: F401 - registers the commands
import models  # noqa: F401 - registers every table
import pytest
from commands.registry import registry
from database import Base
from models.app import App
from models.license import License
from models.user import User
from payments import registry as providers
from payments.base import CheckoutResult, PaymentProvider, PortalResult, unverified
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tenancy import tenant_scope
from utils.errors import NotFoundError, ValidationError

from config import get_settings


class FakePay(PaymentProvider):
    name = "fakepay"
    supports_checkout = supports_portal = supports_refund = supports_subscriptions = True
    calls: ClassVar[list] = []
    portal_url = "https://pay.example.test/portal"

    def is_available(self, settings):
        return True

    async def create_checkout(self, settings, *, product, owner_id, success_url,
                              cancel_url, tenant_id=None, tier="standard"):
        FakePay.calls.append(("checkout", product.app_id, owner_id, tenant_id, tier))
        return CheckoutResult("https://pay.example.test/c/1", "sess1", self.name)

    async def create_portal(self, settings, *, provider_customer_id, return_url):
        FakePay.calls.append(("portal", provider_customer_id))
        return PortalResult(FakePay.portal_url, self.name)

    async def refund(self, settings, *, provider_payment_id):
        FakePay.calls.append(("refund", provider_payment_id))

    async def cancel_subscription(self, settings, *, provider_subscription_id):
        FakePay.calls.append(("cancel", provider_subscription_id))

    def parse_webhook(self, settings, payload, headers):
        return unverified(self.name)


class NoPortal(FakePay):
    name = "noportal"
    create_portal = PaymentProvider.create_portal


@pytest.fixture(autouse=True)
def fake_providers():
    saved = dict(providers._PROVIDERS)
    settings = get_settings()
    saved_cfg = settings.payment_providers
    providers.register(FakePay)
    providers.register(NoPortal)
    sold = {"products": {"app": {"price_id": "p_std"}, "app:pro": {"price_id": "p_pro"}}}
    settings.payment_providers = {"fakepay": sold, "noportal": sold}
    FakePay.calls = []
    FakePay.portal_url = "https://pay.example.test/portal"
    yield
    providers._PROVIDERS.clear()
    providers._PROVIDERS.update(saved)
    settings.payment_providers = saved_cfg


@pytest.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        session.add(App(id="app1", name="App", slug="app",
                        redirect_urls=["https://shop.example.test/done"]))
        for uid, sa in (("u1", False), ("u2", False), ("adm", True)):
            session.add(User(id=uid, username=uid, email=f"{uid}@example.test",
                             password_hash="x", is_superadmin=sa))
        session.add(License(id="L1", user_id="u1", app_id="app1", key="K1", key_hash="h1",
                            tenant_id="t1", payment_provider="fakepay",
                            provider_customer_id="cus1", provider_subscription_id="sub1",
                            provider_payment_id="pay1"))
        session.add(License(id="L2", user_id="u1", app_id="app1", key="K2", key_hash="h2",
                            payment_provider="noportal", provider_customer_id="cus2"))
        session.add(License(id="FREE", user_id="u1", app_id="app1", key="K3", key_hash="h3"))
        await session.flush()
        yield session
    await engine.dispose()


def _user(uid, superadmin=False):
    return SimpleNamespace(id=uid, is_superadmin=superadmin)


async def _call(db, code, user, **params):
    cmd = registry.get(code)
    assert cmd is not None, code
    if cmd.params_model:
        params = cmd.params_model(**params).model_dump(exclude_none=True)
    return await cmd.handler(db, user, **params)


OK = "https://shop.example.test/done"


def test_commands_are_registered_with_the_right_gates():
    for code in ("PAYMENT.PROVIDERS", "PAYMENT.CHECKOUT", "PAYMENT.PORTAL",
                 "PAYMENT.REFUND", "PAYMENT.CANCEL"):
        assert registry.get(code).auth_required, code
    assert registry.get("PAYMENT.REFUND").permissions == ["license.manage"]
    with pytest.raises(PydanticValidationError):
        registry.get("PAYMENT.CHECKOUT").params_model(
            provider="fakepay", app_slug="app", success_url=OK, cancel_url=OK, tier="a b")


async def test_providers_lists_what_is_configured(db):
    out = await _call(db, "PAYMENT.PROVIDERS", _user("u1"))
    names = {p["name"] for p in out["providers"]}
    assert {"fakepay", "noportal"} <= names


async def test_checkout_licenses_the_caller_in_the_current_tenant(db):
    with tenant_scope("t1"):
        out = await _call(db, "PAYMENT.CHECKOUT", _user("u2"), provider="fakepay",
                          app_slug="app", success_url=OK, cancel_url=OK + "?x=1", tier="pro")
    assert out == {"checkout_url": "https://pay.example.test/c/1", "session_id": "sess1",
                   "provider": "fakepay"}
    assert FakePay.calls == [("checkout", "app1", "u2", "t1", "pro")]


async def test_checkout_refuses_a_tier_without_its_own_price(db):
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.CHECKOUT", _user("u2"), provider="fakepay",
                    app_slug="app", success_url=OK, cancel_url=OK, tier="enterprise")
    assert FakePay.calls == []


@pytest.mark.parametrize("bad", ["https://evil.example.test/done", "http://shop.example.test/done",
                                 "javascript:alert(1)", "//shop.example.test/x", "not a url"])
async def test_checkout_refuses_foreign_or_insecure_return_links(db, bad):
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.CHECKOUT", _user("u1"), provider="fakepay", app_slug="app",
                    success_url=bad, cancel_url=OK)
    assert FakePay.calls == []


async def test_checkout_unknown_provider_or_app(db):
    with pytest.raises(NotFoundError):
        await _call(db, "PAYMENT.CHECKOUT", _user("u1"), provider="nope", app_slug="app",
                    success_url=OK, cancel_url=OK)
    with pytest.raises(NotFoundError):
        await _call(db, "PAYMENT.CHECKOUT", _user("u1"), provider="fakepay", app_slug="nope",
                    success_url=OK, cancel_url=OK)


async def test_portal_only_for_the_owner(db):
    out = await _call(db, "PAYMENT.PORTAL", _user("u1"), license_id="L1", return_url=OK)
    assert out["portal_url"] == "https://pay.example.test/portal"
    with pytest.raises(NotFoundError):
        await _call(db, "PAYMENT.PORTAL", _user("u2"), license_id="L1", return_url=OK)
    out = await _call(db, "PAYMENT.PORTAL", _user("adm", True), license_id="L1", return_url=OK)
    assert out["provider"] == "fakepay"


async def test_portal_refuses_bad_links_and_unsupported_providers(db):
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.PORTAL", _user("u1"), license_id="L1",
                    return_url="https://evil.example.test/")
    FakePay.portal_url = "http://pay.example.test/portal"
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.PORTAL", _user("u1"), license_id="L1", return_url=OK)
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.PORTAL", _user("u1"), license_id="L2", return_url=OK)
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.PORTAL", _user("u1"), license_id="FREE", return_url=OK)


async def test_refund_and_cancel(db):
    out = await _call(db, "PAYMENT.REFUND", _user("adm", True), license_id="L1")
    assert out["refund_requested"] and ("refund", "pay1") in FakePay.calls
    with pytest.raises(NotFoundError):
        await _call(db, "PAYMENT.REFUND", _user("adm", True), license_id="FREE")
    out = await _call(db, "PAYMENT.CANCEL", _user("u1"), license_id="L1")
    assert out["cancel_requested"] and ("cancel", "sub1") in FakePay.calls
    with pytest.raises(NotFoundError):
        await _call(db, "PAYMENT.CANCEL", _user("u2"), license_id="L1")
    with pytest.raises(ValidationError):
        await _call(db, "PAYMENT.CANCEL", _user("u1"), license_id="L2")


async def test_other_tenants_licences_read_as_missing(db):
    with tenant_scope("t2"):
        with pytest.raises(NotFoundError):
            await _call(db, "PAYMENT.REFUND", _user("adm", True), license_id="L1")
        with pytest.raises(NotFoundError):
            await _call(db, "PAYMENT.CANCEL", _user("u1"), license_id="L1")
    assert FakePay.calls == []
    with tenant_scope("t1"):
        await _call(db, "PAYMENT.REFUND", _user("adm", True), license_id="L1")
    assert FakePay.calls == [("refund", "pay1")]
