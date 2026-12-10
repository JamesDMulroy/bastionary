"""Presigned download links and the storage redirect behind them.

Link: GET {app_url}/api/downloads/serve/{license_id}/{product_id}?uid=&exp=&n=&sig=
  sig = HMAC-SHA256(K, json([v, license_id, product_id, uid, exp, nonce])), hex,
  K   = HMAC-SHA256(jwt_secret, "bastionary/download-link/v1") (domain-separated,
        so a link signature is never valid as any other jwt_secret HMAC).
  exp is at most MAX_LINK_TTL_SECONDS after issue. The nonce is recorded at issue
  and redeemed once by an atomic conditional UPDATE (the EntitlementClaim.jti
  mechanism), so a copied or replayed link is refused.

Serving: the product's download_url is never handed out. It must name an object in
the configured S3-compatible bucket ("s3://bucket/key" or a bare key); the serve
route redirects to a SigV4 presigned GET valid for STORAGE_URL_TTL_SECONDS.
A plain http(s) download_url is a public permanent URL and is refused unless
BASTION_ALLOW_PUBLIC_DOWNLOAD_URL=true, which logs a warning on every use.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlparse

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.download_link_nonce import DownloadLinkNonce
from utils.errors import BastionError

log = logging.getLogger("bastion.downloads")

LINK_VERSION = "dl1"
MAX_LINK_TTL_SECONDS = 300            # hard ceiling: <= 5 minutes
STORAGE_URL_TTL_SECONDS = 300
CLOCK_SKEW_SECONDS = 30
SERVE_PATH = "/api/downloads/serve"
_KEY_LABEL = b"bastionary/download-link/v1"
_MAX_FIELD = 128


class DownloadLinkError(BastionError):
    def __init__(self, code: str, message: str, status: int = 403):
        super().__init__(code, message, status)


# ── link signing ─────────────────────────────────────────────────────────────

def _link_key(secret: str) -> bytes:
    return hmac.new(secret.encode(), _KEY_LABEL, hashlib.sha256).digest()


def link_signature(secret: str, license_id: str, product_id: str, uid: str, exp: int, nonce: str) -> str:
    msg = json.dumps([LINK_VERSION, license_id, product_id, uid, int(exp), nonce], separators=(",", ":"))
    return hmac.new(_link_key(secret), msg.encode(), hashlib.sha256).hexdigest()


async def issue_link(db: AsyncSession, *, base_url: str, secret: str, license_id: str, product_id: str,
                     user_id: str, ttl_seconds: int = MAX_LINK_TTL_SECONDS, now: int | None = None) -> dict[str, Any]:
    """Record a single-use nonce and return a signed serve URL (<= 5 minutes)."""
    now = int(time.time()) if now is None else now
    ttl = max(1, min(int(ttl_seconds), MAX_LINK_TTL_SECONDS))
    exp = now + ttl
    nonce = secrets.token_urlsafe(18)
    # Opportunistic cleanup of long-dead nonces keeps the table small.
    await db.execute(delete(DownloadLinkNonce).where(DownloadLinkNonce.expires_at < now - 3600))
    db.add(DownloadLinkNonce(nonce=nonce, license_id=license_id, product_id=product_id,
                             user_id=user_id, expires_at=exp))
    await db.flush()
    sig = link_signature(secret, license_id, product_id, user_id, exp, nonce)
    url = (f"{base_url.rstrip('/')}{SERVE_PATH}/{quote(license_id, safe='')}/{quote(product_id, safe='')}"
           f"?uid={quote(user_id, safe='')}&exp={exp}&n={quote(nonce, safe='')}&sig={sig}")
    return {"url": url, "expires_at": exp, "expires_in": ttl}


def verify_link(secret: str, license_id: str, product_id: str, uid: str, exp: int, nonce: str, sig: str,
                now: int | None = None) -> None:
    """Check signature and lifetime only (no DB). Raises DownloadLinkError."""
    now = int(time.time()) if now is None else now
    fields = (license_id, product_id, uid, nonce, sig)
    if not all(isinstance(f, str) and 0 < len(f) <= _MAX_FIELD for f in fields) or not isinstance(exp, int):
        raise DownloadLinkError("INVALID_SIGNATURE", "Presigned URL is invalid", 403)
    expected = link_signature(secret, license_id, product_id, uid, exp, nonce)
    if not hmac.compare_digest(expected, sig):
        raise DownloadLinkError("INVALID_SIGNATURE", "Presigned URL is invalid", 403)
    if exp <= now:
        raise DownloadLinkError("LINK_EXPIRED", "Presigned URL has expired", 403)
    if exp - now > MAX_LINK_TTL_SECONDS + CLOCK_SKEW_SECONDS:
        raise DownloadLinkError("INVALID_SIGNATURE", "Presigned URL lifetime is invalid", 403)


async def redeem_link(db: AsyncSession, *, secret: str, license_id: str, product_id: str, uid: str,
                      exp: int, nonce: str, sig: str, now: int | None = None) -> None:
    """Verify the link and spend its nonce exactly once."""
    verify_link(secret, license_id, product_id, uid, exp, nonce, sig, now)
    spent = await db.execute(
        update(DownloadLinkNonce)
        .where(DownloadLinkNonce.nonce == nonce, DownloadLinkNonce.license_id == license_id,
               DownloadLinkNonce.product_id == product_id, DownloadLinkNonce.user_id == uid,
               DownloadLinkNonce.redemption_count < 1)
        .values(redemption_count=DownloadLinkNonce.redemption_count + 1)
    )
    if spent.rowcount != 1:
        known = (await db.execute(
            select(DownloadLinkNonce.id).where(DownloadLinkNonce.nonce == nonce))).first()
        if known is None:
            raise DownloadLinkError("INVALID_SIGNATURE", "Presigned URL was not issued here", 403)
        raise DownloadLinkError("LINK_REPLAYED", "Presigned URL has already been used", 403)


# ── storage backend ──────────────────────────────────────────────────────────

def storage_configured(settings: Any) -> bool:
    return bool(getattr(settings, "download_s3_bucket", "")
                and getattr(settings, "download_s3_access_key_id", "")
                and getattr(settings, "download_s3_secret_access_key", ""))


def s3_presign_get(*, endpoint: str, bucket: str, key: str, region: str, access_key: str, secret_key: str,
                   expires: int, now: datetime | None = None, path_style: bool = True) -> str:
    """AWS SigV4 query-string presigned GET (works for S3, R2, MinIO, B2, Spaces)."""
    now = now or datetime.now(timezone.utc)
    amz_date, datestamp = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    ep = urlparse(endpoint)
    scheme, host = ep.scheme or "https", ep.netloc
    path_key = quote(key.lstrip("/"), safe="/-_.~")
    if path_style:
        uri = f"/{quote(bucket, safe='')}/{path_key}"
    else:
        host = f"{bucket}.{host}"
        uri = f"/{path_key}"
    scope = f"{datestamp}/{region}/s3/aws4_request"
    params = {
        "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
        "X-Amz-Credential": f"{access_key}/{scope}",
        "X-Amz-Date": amz_date,
        "X-Amz-Expires": str(int(expires)),
        "X-Amz-SignedHeaders": "host",
    }
    query = "&".join(f"{quote(k, safe='-_.~')}={quote(v, safe='-_.~')}" for k, v in sorted(params.items()))
    canonical = "\n".join(["GET", uri, query, f"host:{host}", "", "host", "UNSIGNED-PAYLOAD"])
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canonical.encode()).hexdigest()])

    def _h(k: bytes, m: str) -> bytes:
        return hmac.new(k, m.encode(), hashlib.sha256).digest()

    k = _h(_h(_h(_h(f"AWS4{secret_key}".encode(), datestamp), region), "s3"), "aws4_request")
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    return f"{scheme}://{host}{uri}?{query}&X-Amz-Signature={signature}"


def resolve_download_target(download_url: str | None, settings: Any) -> str:
    """Return the URL to redirect to, or raise. Never returns a permanent URL silently."""
    if not download_url:
        raise DownloadLinkError("NOT_FOUND", "Product has no download", 404)
    parsed = urlparse(download_url)
    scheme = parsed.scheme.lower()
    if scheme in ("http", "https"):
        if getattr(settings, "allow_public_download_url", False):
            log.warning("Serving a public permanent download_url for host %s; configure "
                        "BASTION_DOWNLOAD_S3_* and store the object privately", parsed.netloc)
            return download_url
        log.warning("Refused to serve a public permanent download_url for host %s "
                    "(set BASTION_ALLOW_PUBLIC_DOWNLOAD_URL=true to allow)", parsed.netloc)
        raise DownloadLinkError("DOWNLOAD_UNAVAILABLE", "Download storage is not configured", 503)
    if not storage_configured(settings):
        raise DownloadLinkError("DOWNLOAD_UNAVAILABLE", "Download storage is not configured", 503)
    bucket = settings.download_s3_bucket
    if scheme == "s3":
        if parsed.netloc != bucket:
            raise DownloadLinkError("DOWNLOAD_UNAVAILABLE", "Download object is outside the configured bucket", 503)
        key = parsed.path.lstrip("/")
    elif scheme == "":
        key = download_url.lstrip("/")
    else:
        raise DownloadLinkError("DOWNLOAD_UNAVAILABLE", "Unsupported download location", 503)
    if not key:
        raise DownloadLinkError("NOT_FOUND", "Product has no download", 404)
    region = getattr(settings, "download_s3_region", "") or "us-east-1"
    endpoint = getattr(settings, "download_s3_endpoint", "")
    return s3_presign_get(
        endpoint=endpoint or f"https://s3.{region}.amazonaws.com", bucket=bucket, key=key, region=region,
        access_key=settings.download_s3_access_key_id, secret_key=settings.download_s3_secret_access_key,
        expires=STORAGE_URL_TTL_SECONDS, path_style=bool(endpoint),
    )
