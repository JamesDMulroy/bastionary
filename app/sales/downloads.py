"""Licensed downloads for product sites.

CHECKOUT.CLAIM_ENTITLEMENT   paid checkout session id -> entitlement token
DOWNLOAD.CLAIM_WITH_LICENSE  licence key              -> entitlement token
DOWNLOAD.GET_URL             entitlement token        -> single-use 5-minute download link

A checkout entitlement exists only once the signed Stripe webhook has issued
the licence (fulfilment.py records the session), so this module never calls
Stripe. A token is 32 random bytes; only its SHA-256 is stored, and it lives
24 hours. Each entitlement mints at most MAX_REDEMPTIONS links, and each
licence at most DOWNLOADS_PER_LICENCE_PER_HOUR. Unknown, inactive and
wrong-product keys all get the same answer.
"""
from __future__ import annotations

import hashlib
import re
import secrets
import time
from datetime import UTC, datetime, timedelta

from models.download import Download
from models.download_entitlement import DownloadEntitlement
from models.license import License
from models.product import Product
from services import download_links
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from sales import SalesError, require_sales

TOKEN_TTL = timedelta(hours=24)
LINK_TTL_SECONDS = 300
MAX_REDEMPTIONS = 3            # a retry plus a second platform
DOWNLOADS_PER_LICENCE_PER_HOUR = 10
PLATFORMS = frozenset({"windows", "macos", "linux", "android", "ios"})
SESSION_ID = re.compile(r"cs_(test|live)_[A-Za-z0-9]{10,250}")
LICENCE_KEY = re.compile(r"[A-Z0-9]{2,16}(-[A-Z0-9]{4}){3,6}")
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def _live(lic: License | None) -> bool:
    return (lic is not None and lic.status == "active"
            and (lic.expires_at is None or lic.expires_at > _now()))


async def _product(db: AsyncSession, slug: str) -> Product | None:
    return (await db.execute(select(Product).where(Product.slug == slug).limit(1))).scalar_one_or_none()


def _mint(row: DownloadEntitlement) -> dict:
    """Give the row its token. Only the hash is kept, so a row is minted once."""
    token = secrets.token_urlsafe(32)
    row.token_hash = _hash(token)
    if row.expires_at is None:
        row.expires_at = _now() + TOKEN_TTL
    return {"ok": True, "entitlement_token": token,
            "expires_at": int(row.expires_at.replace(tzinfo=UTC).timestamp())}


def record_checkout(db: AsyncSession, *, session_id: str, license_id: str, product_slug: str) -> None:
    """Called by fulfilment once the licence for a checkout exists."""
    # The session id rides in the success URL, so it is a bearer secret: its
    # clock starts now, not at the first claim.
    db.add(DownloadEntitlement(checkout_session_id=session_id, license_id=license_id,
                               product_slug=product_slug, expires_at=_now() + TOKEN_TTL))


async def claim_entitlement(db: AsyncSession, *, product_id: str, checkout_session_id: str) -> dict:
    require_sales()
    if not SESSION_ID.fullmatch(checkout_session_id or ""):
        raise SalesError("VALIDATION_ERROR", "Invalid checkout session id", 400)
    row = (await db.execute(select(DownloadEntitlement).where(
        DownloadEntitlement.checkout_session_id == checkout_session_id)
        .with_for_update())).scalar_one_or_none()  # two parallel claims must not both mint
    if row is None or row.product_slug != product_id:
        # The webhook has not arrived yet (or the session is not ours); the site retries.
        return {"ok": False, "error": "pending"}
    if row.expires_at is not None and row.expires_at <= _now():
        raise SalesError("ENTITLEMENT_EXPIRED",
                         "This checkout link has expired; use the licence key from your email", 401)
    if not _live(await db.get(License, row.license_id)):
        raise SalesError("LICENSE_INACTIVE", "Licence is not active", 403)
    if row.token_hash is not None:
        # A second claim must not swap out the buyer's live token.
        raise SalesError("ENTITLEMENT_CLAIMED",
                         "This checkout was already claimed; use the licence key from your email", 409)
    return _mint(row)


async def claim_with_license(db: AsyncSession, *, product_id: str, license_key: str) -> dict:
    invalid = SalesError("LICENSE_INVALID", "That licence key is not valid for this product", 403)
    key = (license_key or "").strip().upper()
    if not LICENCE_KEY.fullmatch(key):
        raise invalid
    lic = (await db.execute(select(License).where(License.key == key))).scalar_one_or_none()
    product = await _product(db, product_id)
    if not _live(lic) or product is None or not product.is_active or lic.app_id != product.app_id:
        raise invalid
    row = DownloadEntitlement(license_id=lic.id, product_slug=product_id)
    db.add(row)
    result = _mint(row)
    await db.flush()
    return result


async def get_download_url(db: AsyncSession, *, product_id: str, platform: str, entitlement_token: str,
                           ip_address: str | None = None, user_agent: str | None = None) -> dict:
    if platform not in PLATFORMS:
        raise SalesError("VALIDATION_ERROR", "Unsupported platform", 400)
    if not _TOKEN.fullmatch(entitlement_token or ""):
        raise SalesError("ENTITLEMENT_INVALID", "Entitlement is not recognised", 401)
    row = (await db.execute(select(DownloadEntitlement).where(
        DownloadEntitlement.token_hash == _hash(entitlement_token)))).scalar_one_or_none()
    if row is None or row.product_slug != product_id:
        raise SalesError("ENTITLEMENT_INVALID", "Entitlement is not recognised", 401)
    if row.expires_at is None or row.expires_at <= _now():
        raise SalesError("ENTITLEMENT_EXPIRED", "Entitlement has expired", 401)
    # Lock the licence row so parallel calls cannot all pass the hourly cap.
    lic = (await db.execute(select(License).where(License.id == row.license_id)
                            .with_for_update())).scalar_one_or_none()
    product = await _product(db, product_id)
    if not _live(lic):
        raise SalesError("LICENSE_INACTIVE", "Licence is not active", 403)
    if product is None or product.app_id != lic.app_id or not product.is_active:
        raise SalesError("ENTITLEMENT_INVALID", "Entitlement is not recognised", 401)

    recent = await db.scalar(select(func.count(Download.id)).where(
        Download.license_id == lic.id, Download.created_at >= _now() - timedelta(hours=1)))
    if (recent or 0) >= DOWNLOADS_PER_LICENCE_PER_HOUR:
        raise SalesError("RATE_LIMITED", "Too many downloads for this licence; try again later", 429)
    spent = await db.execute(
        update(DownloadEntitlement)
        .where(DownloadEntitlement.id == row.id, DownloadEntitlement.redemption_count < MAX_REDEMPTIONS)
        .values(redemption_count=DownloadEntitlement.redemption_count + 1))
    if spent.rowcount != 1:
        raise SalesError("ENTITLEMENT_REPLAYED", "This entitlement has been used up; claim a new one", 401)

    db.add(Download(license_id=lic.id, product_id=product.id, user_id=lic.user_id, created_at=_now(),
                    version=product.version or "", ip_address=ip_address,
                    user_agent=(user_agent or "")[:512] or None))
    await db.flush()
    settings = get_settings()
    link = await download_links.issue_link(
        db, base_url=settings.app_url, secret=settings.jwt_secret, license_id=lic.id,
        product_id=product.id, user_id=lic.user_id, ttl_seconds=LINK_TTL_SECONDS, now=int(time.time()))
    return {"url": link["url"], "expires_at": link["expires_at"], "expires_in": link["expires_in"],
            "platform": platform, "version": product.version, "filename": product.download_filename}
