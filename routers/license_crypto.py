"""REST routes for the license crypto service.

Sprint follow-up #15 — thin read-only status surface backed by
`services.license_crypto` (Ed25519 license signing/verification and
key management primitives for offline license tokens).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/license-crypto", tags=["license_crypto"])


@router.get("/status")
async def get_license_crypto_status(user: User = Depends(require_superadmin)):
    """Return license crypto service status."""
    return success_response(
        "LICENSE_CRYPTO.STATUS",
        await build_service_status_payload("license_crypto"),
    )
