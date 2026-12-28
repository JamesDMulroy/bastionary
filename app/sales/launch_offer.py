"""Launch offer: the first N people to ask get a free licence for a sold product.

Configured per product in sales_products: ``"launch_offer": {"limit": 100,
"require_human": true}``. No ``launch_offer`` key, sales switched off, or a
limit under 1 means the offer is closed.

The cap is held by the database, not by locks: a claim takes slot
``seq = count + 1`` inside a savepoint, and (product_slug, seq) and
(product_slug, email) are both unique. A racing claim that read the same count
hits IntegrityError, its savepoint rolls back with no licence left behind, and
it retries with the fresh count. One email claims once per product; a repeat
gets the same answer and no second email, so the form cannot be used to flood
someone's inbox. Per-IP limits come from the command rate limiter.
"""
from __future__ import annotations

import re

from models.launch_offer_claim import LaunchOfferClaim
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from sales import SalesError, sales_on
from sales.checkout import sold_product
from sales.fulfilment import deliver_licence

TIER = "launch-offer"
MAX_LIMIT = 100_000
_MAX_ATTEMPTS = 8
_EMAIL_RE = re.compile(r"^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{1,63}$")
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,127}$")

CLAIM_RESPONSE = {
    "ok": True,
    "message": "If this email is eligible, your free licence key has been sent to it.",
}


def offer_limit(slug: str) -> int:
    """The offer's size, or 0 when there is no open offer for the product."""
    if not sales_on():
        return 0
    cfg = (get_settings().sales_products or {}).get(slug)
    offer = cfg.get("launch_offer") if isinstance(cfg, dict) else None
    limit = offer.get("limit") if isinstance(offer, dict) else None
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        return 0
    return limit


def _requires_human(slug: str) -> bool:
    offer = (get_settings().sales_products or {}).get(slug, {}).get("launch_offer", {})
    return offer.get("require_human", True) is not False


def _slug(value) -> str:
    slug = str(value or "").strip().lower()
    if not _SLUG_RE.fullmatch(slug):
        raise SalesError("VALIDATION_ERROR", "Invalid product_slug", 422)
    return slug


async def _claimed(db: AsyncSession, slug: str) -> int:
    return (await db.execute(select(func.count()).select_from(LaunchOfferClaim)
                             .where(LaunchOfferClaim.product_slug == slug))).scalar_one()


async def offer_status(db: AsyncSession, *, product_slug) -> dict:
    slug = _slug(product_slug)
    limit = offer_limit(slug)
    if not limit:
        return {"open": False, "remaining": 0}
    remaining = max(0, limit - await _claimed(db, slug))
    return {"open": remaining > 0, "remaining": remaining}


async def claim_offer(db: AsyncSession, *, product_slug, email, human=None, website=None) -> dict:
    slug = _slug(product_slug)
    address = str(email or "").strip().lower()
    if not _EMAIL_RE.fullmatch(address):
        raise SalesError("VALIDATION_ERROR", "Invalid email address", 422)
    limit = offer_limit(slug)
    if not limit:
        raise SalesError("OFFER_NOT_AVAILABLE", "There is no launch offer for this product", 404)
    if _requires_human(slug) and human is not True:
        raise SalesError("VALIDATION_ERROR", "Please tick the box to confirm you are human.", 422)
    if str(website or "").strip():
        return dict(CLAIM_RESPONSE)  # the hidden trap field was filled: a bot. Same answer, nothing sent.
    product, cfg = await sold_product(db, slug)

    for _ in range(_MAX_ATTEMPTS):
        count = await _claimed(db, slug)
        if count >= limit:
            raise SalesError("OFFER_ENDED", "The launch offer has ended", 410)
        repeat = (await db.execute(select(LaunchOfferClaim.id).where(
            LaunchOfferClaim.product_slug == slug, LaunchOfferClaim.email == address))).first()
        if repeat:
            return dict(CLAIM_RESPONSE)
        try:
            async with db.begin_nested():
                claim = LaunchOfferClaim(product_slug=slug, email=address, seq=count + 1)
                db.add(claim)
                await db.flush()  # the unique constraints settle any race here
        except IntegrityError:
            continue
        claim.license_id = await deliver_licence(
            db, product, cfg, address, tier=TIER, paid=False,
            metadata={"source": "launch_offer", "product_slug": slug, "offer_seq": count + 1},
        )
        await db.flush()
        return dict(CLAIM_RESPONSE)
    raise SalesError("BUSY", "Please try again in a moment", 503)
