"""CHECKOUT.CREATE_GUEST_SESSION: start a Stripe checkout for a buyer with no account.

The client names only the product and, in site mode, a path on that product's
own site. Prices and origins come from operator settings, never from the
request, so a caller can neither change the price nor redirect anywhere else.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from models.product import Product
from sales import SalesError, product_config
from sales import stripe_api

# A plain path: leading "/", then unreserved characters and "/" only. No "%",
# "\\", "?", "#", ":" or "@", and no "//" or dot segments (checked below), so it
# can never change the origin it is appended to.
_PATH_RE = re.compile(r"^/[A-Za-z0-9._~/-]{0,255}$")
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{1,63}$")


def checked_path(path: str | None, field: str) -> str:
    if path is None or path == "":
        return "/"
    if (not isinstance(path, str) or not _PATH_RE.fullmatch(path) or "//" in path
            or "/../" in f"{path}/" or "/./" in f"{path}/"):
        raise SalesError("VALIDATION_ERROR", f"{field} must be a plain path on the product site")
    return path


def site_origin(cfg: dict) -> str:
    """The product's configured site origin, normalised; misconfiguration fails closed."""
    raw = cfg.get("site_origin")
    parts = urlsplit(raw.strip()) if isinstance(raw, str) else None
    host = (parts.hostname or "") if parts else ""
    secure = parts is not None and (parts.scheme == "https" or (parts.scheme == "http" and host in _LOCAL_HOSTS))
    if (not secure or not host or parts.username or parts.password or parts.query
            or parts.fragment or parts.path not in ("", "/")):
        raise SalesError("SALES_UNAVAILABLE", "Checkout is misconfigured for this product", 503)
    return f"{parts.scheme}://{parts.netloc.lower()}"


def hosted_return(cfg: dict) -> dict:
    """Validated hosted-return settings, or SALES_UNAVAILABLE when the product has none."""
    raw = cfg.get("hosted_return")
    if not isinstance(raw, dict):
        raise SalesError("SALES_UNAVAILABLE", "Hosted return is not enabled for this product", 404)
    name = raw.get("display_name", "")
    support = raw.get("support_email", "")
    accent = raw.get("accent_color", "#4f46e5")
    if (not isinstance(name, str) or len(name) > 128 or not isinstance(support, str)
            or (support and not _EMAIL_RE.fullmatch(support))
            or not isinstance(accent, str) or not _COLOR_RE.fullmatch(accent)):
        raise SalesError("SALES_UNAVAILABLE", "Hosted return is misconfigured", 503)
    try:
        back = checked_path(raw.get("back_path"), "hosted_return.back_path")
    except SalesError:
        raise SalesError("SALES_UNAVAILABLE", "Hosted return is misconfigured", 503)
    return {"display_name": name, "support_email": support, "accent_color": accent.lower(),
            "back_url": site_origin(cfg) + back}


async def sold_product(db: AsyncSession, slug: str) -> tuple[Product, dict]:
    cfg = product_config(slug)
    product = (await db.execute(select(Product).where(Product.slug == slug))).scalar_one_or_none()
    if product is None or not product.is_active:
        raise SalesError("SALES_UNAVAILABLE", "This product is not sold here", 404)
    return product, cfg


async def create_guest_session(db: AsyncSession, *, product_slug: str, success_mode: str = "site",
                               success_path: str | None = None, cancel_path: str | None = None) -> dict:
    if success_mode not in ("site", "hosted"):
        raise SalesError("VALIDATION_ERROR", "success_mode must be site or hosted")
    # Hosted mode ignores success_path: only operator settings choose that page.
    success = checked_path(success_path, "success_path") if success_mode == "site" else None
    cancel = checked_path(cancel_path, "cancel_path")
    product, cfg = await sold_product(db, product_slug)
    origin = site_origin(cfg)
    price = cfg.get("stripe_price_id")
    if not isinstance(price, str) or not price.startswith("price_"):
        raise SalesError("SALES_UNAVAILABLE", "This product has no price configured", 503)
    if success_mode == "hosted":
        hosted_return(cfg)  # fail before creating a session if the page is not set up
        success_url = f"{get_settings().app_url.rstrip('/')}/thanks?session_id={{CHECKOUT_SESSION_ID}}"
    else:
        success_url = f"{origin}{success}?session_id={{CHECKOUT_SESSION_ID}}"
    session = await stripe_api.create_checkout_session({
        "mode": "payment",
        "line_items": [{"price": price, "quantity": 1}],
        "success_url": success_url,
        "cancel_url": f"{origin}{cancel}",
        "customer_creation": "always",
        "allow_promotion_codes": bool(cfg.get("allow_promotion_codes", True)),
        "metadata": {"product_slug": product.slug},
    })
    url = session.get("url")
    if not isinstance(url, str) or not url.startswith("https://checkout.stripe.com/"):
        raise SalesError("PAYMENT_PROVIDER_ERROR", "Checkout could not be started", 502)
    return {"checkout_url": url}
