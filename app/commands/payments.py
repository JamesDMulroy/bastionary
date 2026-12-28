"""Payment commands: PAYMENT.PROVIDERS, .CHECKOUT, .PORTAL, .REFUND, .CANCEL.

A checkout always licenses the signed-in user, and its return links must be
https on one of the app's own origins. Portal and cancel act only on the
caller's own licence; a refund needs license.manage. The webhook, not these
commands, changes licence state, so a refund or cancel shows once the provider
confirms it.
"""
from types import SimpleNamespace
from urllib.parse import urlsplit

import services.app as app_svc
from models.license import License
from payments import registry as providers
from pydantic import BaseModel, Field
from tenancy import get_current_tenant
from utils.errors import NotFoundError, ValidationError

from commands.registry import registry
from config import get_settings


class CheckoutParams(BaseModel):
    provider: str = Field(min_length=1, max_length=32)
    app_slug: str = Field(min_length=1, max_length=128)
    success_url: str = Field(min_length=1, max_length=2048)
    cancel_url: str = Field(min_length=1, max_length=2048)
    tier: str = Field("standard", min_length=1, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")


class LicenseParams(BaseModel):
    license_id: str = Field(min_length=1, max_length=64)


class PortalParams(LicenseParams):
    return_url: str = Field(min_length=1, max_length=2048)


class NoParams(BaseModel):
    pass


def _origin(url: str) -> str | None:
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not parts.scheme or not parts.netloc:
        return None
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def _allowed_return(url: str, app, settings) -> str:
    """Only https links back to the app's own redirect origins or this server."""
    origin = _origin(url)
    allowed = {o for o in (_origin(u) for u in [*(app.redirect_urls or []), settings.app_url]
                           if isinstance(u, str)) if o}
    if not origin or not origin.startswith("https://") or origin not in allowed:
        raise ValidationError("Return links must be https on one of the app's own addresses")
    return url


def _not_supported(exc: NotImplementedError) -> ValidationError:
    return ValidationError(str(exc) or "Not supported by this payment provider")


def _in_scope(lic: License | None) -> License | None:
    """A licence from another tenant reads as missing while a tenant scope is active."""
    tenant = get_current_tenant()
    if lic is not None and tenant and lic.tenant_id != tenant:
        return None
    return lic


async def _own_licence(db, user, license_id: str) -> License:
    lic = _in_scope(await db.get(License, license_id))
    if lic is None or (lic.user_id != user.id and not user.is_superadmin):
        raise NotFoundError("License", license_id)
    if not lic.payment_provider:
        raise ValidationError("This licence was not bought through a payment provider")
    return lic


async def payment_providers(db, user, **params):
    return {"providers": providers.list_providers(get_settings())}


async def payment_checkout(db, user, **params):
    settings = get_settings()
    adapter = providers.get_provider(params["provider"], settings)
    app = await app_svc.get_app(db, slug=params["app_slug"])
    tier = params.get("tier", "standard")
    # Each tier is sold at its own price: "<slug>" is the standard tier and
    # "<slug>:<tier>" any other. A tier with no price of its own is not for sale.
    price_key = app.slug if tier == "standard" else f"{app.slug}:{tier}"
    if not adapter.price_for(settings, price_key):
        raise ValidationError("This tier is not for sale through this provider")
    result = await adapter.create_checkout(
        settings, product=SimpleNamespace(slug=price_key, app_id=app.id), owner_id=user.id,
        success_url=_allowed_return(params["success_url"], app, settings),
        cancel_url=_allowed_return(params["cancel_url"], app, settings),
        tenant_id=get_current_tenant(), tier=tier)
    return {"checkout_url": result.checkout_url, "session_id": result.session_id,
            "provider": result.provider}


async def payment_portal(db, user, **params):
    settings = get_settings()
    lic = await _own_licence(db, user, params["license_id"])
    if not lic.provider_customer_id:
        raise ValidationError("This licence has no billing account")
    app = await app_svc.get_app(db, app_id=lic.app_id)
    adapter = providers.get_provider(lic.payment_provider, settings)
    try:
        result = await adapter.create_portal(
            settings, provider_customer_id=lic.provider_customer_id,
            return_url=_allowed_return(params["return_url"], app, settings))
    except NotImplementedError as exc:
        raise _not_supported(exc) from None
    if not isinstance(result.portal_url, str) or not result.portal_url.startswith("https://"):
        raise ValidationError("The billing portal could not be opened")
    return {"portal_url": result.portal_url, "provider": result.provider}


async def payment_refund(db, user, **params):
    settings = get_settings()
    lic = _in_scope(await db.get(License, params["license_id"]))
    if lic is None or not lic.payment_provider or not lic.provider_payment_id:
        raise NotFoundError("License payment", params["license_id"])
    adapter = providers.get_provider(lic.payment_provider, settings)
    try:
        await adapter.refund(settings, provider_payment_id=lic.provider_payment_id)
    except NotImplementedError as exc:
        raise _not_supported(exc) from None
    return {"refund_requested": True, "license_id": lic.id, "provider": lic.payment_provider}


async def payment_cancel(db, user, **params):
    settings = get_settings()
    lic = await _own_licence(db, user, params["license_id"])
    if not lic.provider_subscription_id:
        raise ValidationError("This licence is not a subscription")
    adapter = providers.get_provider(lic.payment_provider, settings)
    try:
        await adapter.cancel_subscription(settings, provider_subscription_id=lic.provider_subscription_id)
    except NotImplementedError as exc:
        raise _not_supported(exc) from None
    return {"cancel_requested": True, "license_id": lic.id, "provider": lic.payment_provider}


registry.register("PAYMENT.PROVIDERS", payment_providers, NoParams, auth_required=True,
                  description="List payment providers and what each supports", category="PAYMENT")
registry.register("PAYMENT.CHECKOUT", payment_checkout, CheckoutParams, auth_required=True,
                  description="Start a hosted checkout that licenses the caller", category="PAYMENT")
registry.register("PAYMENT.PORTAL", payment_portal, PortalParams, auth_required=True,
                  description="Open the billing portal for one of the caller's licences", category="PAYMENT")
registry.register("PAYMENT.REFUND", payment_refund, LicenseParams, auth_required=True,
                  permissions=["license.manage"], description="Refund a licence's payment",
                  category="PAYMENT")
registry.register("PAYMENT.CANCEL", payment_cancel, LicenseParams, auth_required=True,
                  description="Cancel the subscription behind one of the caller's licences",
                  category="PAYMENT")
