"""REST routes for the field encryption service.

Read-only status surface exposing whether at-rest encryption is enabled
and metadata about the active key (no key material). Backed by
`services.encryption`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/encryption", tags=["encryption"])


@router.get("/status")
async def get_encryption_status(user: User = Depends(require_superadmin)):
    """Return encryption service health. Never returns key material."""
    return success_response(
        "ENCRYPTION.STATUS",
        await build_service_status_payload("encryption"),
    )
