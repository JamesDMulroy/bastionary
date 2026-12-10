"""REST routes for the discoverable credentials service.

Sprint follow-up #9 — thin read-only status surface backed by
`services.discoverable_credentials` (WebAuthn discoverable / resident
credential registry).
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/discoverable-credentials", tags=["discoverable_credentials"])


@router.get("/status")
async def get_discoverable_credentials_status(user: User = Depends(require_superadmin)):
    """Return discoverable credentials service status."""
    return success_response(
        "DISCOVERABLE_CREDENTIALS.STATUS",
        await build_service_status_payload("discoverable_credentials"),
    )
