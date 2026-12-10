"""REST routes for the HaveIBeenPwned integration service.

Read-only status surface exposing whether the HIBP-backed credential
breach lookup is active. Backed by `services.haveibeenpwned`.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from routers._service_status import build_service_status_payload
from utils.errors import success_response

router = APIRouter(prefix="/haveibeenpwned", tags=["haveibeenpwned"])


@router.get("/status")
async def get_haveibeenpwned_status(user: User = Depends(require_superadmin)):
    """Return HIBP integration service health: active flag + counters."""
    return success_response(
        "HAVEIBEENPWNED.STATUS",
        await build_service_status_payload("haveibeenpwned"),
    )
