"""Download routes — presigned URLs and download history."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from middleware.auth import require_user
from models.license import License
from models.product import Product
from models.user import User
from services import download_links
from utils.errors import BastionError, NotFoundError, api_error, error_response, success_response

router = APIRouter(prefix="/downloads", tags=["downloads"])


def _license_expired(lic: License) -> bool:
    if lic.expires_at is None:
        return False
    # DateTime columns store naive UTC; also accept timezone-aware values.
    expires_at = lic.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= datetime.now(timezone.utc)


@router.get("/presign/{license_id}")
async def presign_download(
    license_id: str,
    ttl_seconds: int = Query(download_links.MAX_LINK_TTL_SECONDS, ge=30, le=download_links.MAX_LINK_TTL_SECONDS,
                             description="URL TTL in seconds (max 300)"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return a single-use signed download URL (<= 5 minutes) for the caller's active licence.

    The URL can be used once without authentication; GET /api/downloads/serve verifies it.
    """
    try:
        lic_result = await db.execute(
            select(License).where(
                License.id == license_id,
                License.user_id == user.id,
                License.status == "active",
            )
        )
        lic = lic_result.scalar_one_or_none()
        if not lic:
            raise NotFoundError("License", license_id)
        if _license_expired(lic):
            raise download_links.DownloadLinkError("LICENSE_INACTIVE", "Licence is not active", 403)

        prod_result = await db.execute(
            select(Product).where(Product.app_id == lic.app_id)
        )
        product = prod_result.scalar_one_or_none()
        if not product or not product.is_active:
            raise NotFoundError("Product", f"for license {license_id}")

        settings = get_settings()
        presigned = await download_links.issue_link(
            db, base_url=settings.app_url, secret=settings.jwt_secret,
            license_id=lic.id, product_id=product.id, user_id=user.id, ttl_seconds=ttl_seconds,
        )
        presigned["license_id"] = lic.id
        presigned["product_id"] = product.id
        presigned["filename"] = product.download_filename
        presigned["version"] = product.version
        presigned["size_bytes"] = product.download_size_bytes

        return success_response("DOWNLOAD.PRESIGN", presigned)
    except BastionError as e:
        return error_response("DOWNLOAD.PRESIGN", e.code, e.message)
    except Exception:
        return error_response("DOWNLOAD.PRESIGN", "INTERNAL_ERROR", "Could not create a download link")


@router.get("/serve/{license_id}/{product_id}")
async def serve_presigned_download(
    license_id: str,
    product_id: str,
    exp: int = Query(...),
    sig: str = Query(...),
    uid: str = Query(..., description="User ID embedded in signed URL"),
    n: str = Query(..., description="Single-use nonce embedded in signed URL"),
    db: AsyncSession = Depends(get_db),
):
    """Serve a presigned download: verify the link, spend its nonce, redirect to storage.

    Unauthenticated; the signature authorises. The redirect target is a short-lived
    presigned storage URL. A public permanent download_url is refused unless
    BASTION_ALLOW_PUBLIC_DOWNLOAD_URL=true.
    """
    try:
        settings = get_settings()
        await download_links.redeem_link(
            db, secret=settings.jwt_secret, license_id=license_id, product_id=product_id,
            uid=uid, exp=exp, nonce=n, sig=sig,
        )
        lic = await db.get(License, license_id)
        if lic is None or lic.user_id != uid or lic.status != "active" or _license_expired(lic):
            raise download_links.DownloadLinkError("LICENSE_INACTIVE", "Licence is not active", 403)
        product = await db.get(Product, product_id)
        if product is None or product.app_id != lic.app_id or not product.is_active:
            raise NotFoundError("Product", product_id)
        target = download_links.resolve_download_target(product.download_url, settings)
        # Commit the spent nonce before the client follows the redirect.
        await db.commit()
        return RedirectResponse(target, status_code=302, headers={
            "Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
        })
    except BastionError as e:
        # Nothing was served, so the nonce stays unspent until the link expires.
        await db.rollback()
        return api_error("DOWNLOAD.SERVE", e)
    except Exception:
        await db.rollback()
        return error_response("DOWNLOAD.SERVE", "INTERNAL_ERROR", "Download failed")
