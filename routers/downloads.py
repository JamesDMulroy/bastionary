"""Download routes — presigned URLs and download history."""

import hashlib
import hmac
import time

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import get_settings
from database import get_db
from middleware.auth import require_user
from models.license import License
from models.product import Product
from models.user import User
from utils.errors import BastionError, NotFoundError, error_response, success_response

router = APIRouter(prefix="/downloads", tags=["downloads"])

# Default presigned URL TTL in minutes
DEFAULT_TTL_MINUTES = 60


def _generate_presigned_url(
    license_id: str,
    product_id: str,
    user_id: str,
    ttl_minutes: int,
    base_url: str,
    secret: str,
) -> dict:
    """Generate an HMAC-signed download URL valid for ttl_minutes.

    URL format: {base_url}/downloads/serve/{license_id}/{product_id}?exp={exp}&sig={sig}
    Signature: HMAC-SHA256(secret, f"{user_id}:{license_id}:{product_id}:{exp}")
    """
    exp = int(time.time()) + (ttl_minutes * 60)
    message = f"{user_id}:{license_id}:{product_id}:{exp}"
    sig = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    url = f"{base_url}/api/v1/downloads/serve/{license_id}/{product_id}?exp={exp}&sig={sig}"
    return {
        "url": url,
        "expires_at": exp,
        "expires_in_seconds": ttl_minutes * 60,
        "license_id": license_id,
        "product_id": product_id,
    }


def _verify_presigned_url(
    license_id: str,
    product_id: str,
    user_id: str,
    exp: int,
    sig: str,
    secret: str,
) -> bool:
    """Verify an HMAC-signed download URL. Returns True if valid and not expired."""
    if time.time() > exp:
        return False
    message = f"{user_id}:{license_id}:{product_id}:{exp}"
    expected = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, sig)


@router.get("/presign/{license_id}")
async def presign_download(
    license_id: str,
    ttl_minutes: int = Query(DEFAULT_TTL_MINUTES, ge=1, le=10080, description="URL TTL in minutes (max 7 days)"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return a time-limited HMAC-signed download URL for a licensed product.

    The signed URL is valid for `ttl_minutes` (default 60 minutes, max 7 days).
    The URL can be used without authentication to download the product.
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

        prod_result = await db.execute(
            select(Product).where(Product.app_id == lic.app_id)
        )
        product = prod_result.scalar_one_or_none()
        if not product:
            raise NotFoundError("Product", f"for license {license_id}")

        settings = get_settings()
        # Use JWT secret as HMAC key (same secret anchors all signed tokens)
        presigned = _generate_presigned_url(
            license_id=lic.id,
            product_id=product.id,
            user_id=user.id,
            ttl_minutes=ttl_minutes,
            base_url=f"http://localhost:{getattr(settings, 'port', 8400)}",
            secret=settings.jwt_secret,
        )
        presigned["filename"] = product.download_filename
        presigned["version"] = product.version
        presigned["size_bytes"] = product.download_size_bytes

        return success_response("DOWNLOAD.PRESIGN", presigned)
    except BastionError as e:
        return error_response("DOWNLOAD.PRESIGN", e.code, e.message)
    except Exception as e:
        return error_response("DOWNLOAD.PRESIGN", "INTERNAL_ERROR", str(e))


@router.get("/serve/{license_id}/{product_id}")
async def serve_presigned_download(
    license_id: str,
    product_id: str,
    exp: int = Query(...),
    sig: str = Query(...),
    uid: str = Query(..., description="User ID embedded in signed URL"),
    db: AsyncSession = Depends(get_db),
):
    """Serve a presigned download — validate HMAC signature and redirect to real URL.

    This endpoint is unauthenticated; the HMAC signature provides authorization.
    After verification, returns the product download URL (redirect or JSON).
    """
    try:
        settings = get_settings()
        valid = _verify_presigned_url(
            license_id=license_id,
            product_id=product_id,
            user_id=uid,
            exp=exp,
            sig=sig,
            secret=settings.jwt_secret,
        )
        if not valid:
            return error_response("DOWNLOAD.SERVE", "INVALID_SIGNATURE", "Presigned URL is invalid or expired")

        prod_result = await db.execute(
            select(Product).where(Product.id == product_id)
        )
        product = prod_result.scalar_one_or_none()
        if not product:
            raise NotFoundError("Product", product_id)

        return success_response("DOWNLOAD.SERVE", {
            "download_url": product.download_url,
            "filename": product.download_filename,
            "version": product.version,
        })
    except BastionError as e:
        return error_response("DOWNLOAD.SERVE", e.code, e.message)
    except Exception as e:
        return error_response("DOWNLOAD.SERVE", "INTERNAL_ERROR", str(e))
