"""Commands for the optional licence-sales module and in-app feedback.

The sales commands answer SALES_DISABLED unless BASTION_SALES_ENABLED is on;
LICENSE.MY_MACHINES, LICENSE.RECOVER, LAUNCH_OFFER.STATUS, DOWNLOAD.* and FEEDBACK.* work either way.
See docs/LICENCE-SALES.md.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from commands.registry import registry
from middleware.command_rate_limiter import register_command_limit
from sales import checkout, downloads, launch_offer, recovery, tokens
from services import feedback


class _Params(BaseModel):
    """Unknown keys are dropped (pydantic's default), so an older app never breaks."""


class GuestCheckoutParams(_Params):
    product_slug: str = Field(min_length=1, max_length=128)
    success_mode: Literal["site", "hosted"] = "site"
    success_path: str | None = Field(None, max_length=256)
    cancel_path: str | None = Field(None, max_length=256)


class ActivateAppParams(_Params):
    license_key: str = Field(min_length=1, max_length=128)
    product_slug: str = Field(min_length=1, max_length=128)
    machine_fingerprint: str = Field(min_length=8, max_length=256)


class RecoverParams(_Params):
    email: str = Field(min_length=3, max_length=255)
    product_slug: str = Field(min_length=1, max_length=128)


class MyMachinesParams(_Params):
    license_key: str = Field(min_length=1, max_length=128)


class OfferStatusParams(_Params):
    product_slug: str = Field(min_length=1, max_length=128)


class ClaimOfferParams(_Params):
    product_slug: str = Field(min_length=1, max_length=128)
    email: str = Field(min_length=3, max_length=320)
    human: bool | None = None
    website: str | None = Field(None, max_length=256)  # hidden trap field


class ClaimEntitlementParams(_Params):
    product_id: str = Field(min_length=1, max_length=128)
    checkout_session_id: str = Field(min_length=1, max_length=255)


class ClaimWithLicenseParams(_Params):
    product_id: str = Field(min_length=1, max_length=128)
    license_key: str = Field(min_length=1, max_length=128)


class DownloadUrlParams(_Params):
    product_id: str = Field(min_length=1, max_length=128)
    platform: str = Field(min_length=1, max_length=16)
    entitlement_token: str = Field(min_length=1, max_length=128)


class FeedbackSubmitParams(_Params):
    product_slug: str = Field(min_length=1, max_length=128)
    kind: str = Field(min_length=1, max_length=16)
    message: str = Field("", max_length=8000)
    app_version: str | None = Field(None, max_length=64)
    rating: int | None = None
    contact_email: str | None = Field(None, max_length=320)
    license_key: str | None = Field(None, max_length=128)


class FeedbackListParams(_Params):
    product_slug: str | None = Field(None, max_length=128)
    kind: str | None = Field(None, max_length=16)
    limit: int = Field(50, ge=1, le=200)
    offset: int = Field(0, ge=0)


async def guest_checkout(db, user, **params):
    return await checkout.create_guest_session(db, **params)


async def activate_app(db, user, **params):
    return await tokens.activate_app(db, **params)


async def my_machines(db, user, **params):
    return await tokens.my_machines(db, **params)


async def offer_status(db, user, **params):
    return await launch_offer.offer_status(db, **params)


async def claim_offer(db, user, **params):
    return await launch_offer.claim_offer(db, **params)


async def claim_entitlement(db, user, **params):
    return await downloads.claim_entitlement(db, **params)


async def claim_with_license(db, user, **params):
    return await downloads.claim_with_license(db, **params)


async def download_url(db, user, client_ip=None, **params):
    return await downloads.get_download_url(db, ip_address=client_ip, **params)


async def feedback_submit(db, user, client_ip=None, **params):
    return await feedback.submit_feedback(db, client_ip=client_ip, **params)


async def recover(db, user, client_ip=None, **params):
    return await recovery.recover_licences(db, client_ip=client_ip, **params)


async def feedback_list(db, user, **params):
    return await feedback.list_feedback(db, **params)


_APPS = "called by apps and product sites"
registry.register("CHECKOUT.CREATE_GUEST_SESSION", guest_checkout, GuestCheckoutParams, auth_required=False,
                  description=f"Start a Stripe Checkout for a sold product ({_APPS})", category="SALES")
registry.register("LICENSE.ACTIVATE_APP", activate_app, ActivateAppParams, auth_required=False,
                  description=f"Activate a licence and get a signed offline token ({_APPS})", category="LICENSE")
registry.register("LICENSE.MY_MACHINES", my_machines, MyMachinesParams, auth_required=False,
                  description=f"List the machines a licence key is active on ({_APPS})", category="LICENSE")
registry.register("LICENSE.RECOVER", recover, RecoverParams, auth_required=False, inject_client_ip=True,
                  description=f"Email a buyer their lost licence keys for a product ({_APPS})", category="LICENSE")
registry.register("LAUNCH_OFFER.STATUS", offer_status, OfferStatusParams, auth_required=False,
                  description=f"Is a product's free launch offer open, and how many are left ({_APPS})", category="SALES")
registry.register("LICENSE.CLAIM_LAUNCH_OFFER", claim_offer, ClaimOfferParams, auth_required=False,
                  description=f"Claim a free launch-offer licence by email ({_APPS})", category="SALES")
registry.register("CHECKOUT.CLAIM_ENTITLEMENT", claim_entitlement, ClaimEntitlementParams, auth_required=False,
                  description=f"Exchange a paid checkout session for a download entitlement ({_APPS})",
                  category="SALES")
registry.register("DOWNLOAD.CLAIM_WITH_LICENSE", claim_with_license, ClaimWithLicenseParams, auth_required=False,
                  description=f"Exchange a licence key for a download entitlement ({_APPS})", category="DOWNLOAD")
registry.register("DOWNLOAD.GET_URL", download_url, DownloadUrlParams, auth_required=False, inject_client_ip=True,
                  description=f"A single-use 5-minute download link for an entitlement ({_APPS})",
                  category="DOWNLOAD")
registry.register("FEEDBACK.SUBMIT", feedback_submit, FeedbackSubmitParams, auth_required=False,
                  inject_client_ip=True, description=f"Send a survey answer or issue report ({_APPS})",
                  category="FEEDBACK")
registry.register("FEEDBACK.LIST", feedback_list, FeedbackListParams, auth_required=True,
                  permissions=["sys.admin"], description="List feedback (admin)", category="FEEDBACK")

# Per caller (IP when anonymous). Generous enough for a person, tight for a script.
for _command, _max, _window in (
    ("CHECKOUT.CREATE_GUEST_SESSION", 5, 60),
    ("LICENSE.ACTIVATE_APP", 5, 60),
    ("LICENSE.MY_MACHINES", 20, 60),
    ("LICENSE.RECOVER", 5, 600),
    ("LAUNCH_OFFER.STATUS", 60, 60),
    ("LICENSE.CLAIM_LAUNCH_OFFER", 5, 600),
    ("FEEDBACK.SUBMIT", 10, 3600),
    ("CHECKOUT.CLAIM_ENTITLEMENT", 30, 60),
    ("DOWNLOAD.CLAIM_WITH_LICENSE", 10, 600),
    ("DOWNLOAD.GET_URL", 10, 60),
):
    register_command_limit(_command, _max, _window)
