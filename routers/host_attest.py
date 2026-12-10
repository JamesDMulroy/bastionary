"""REST routes for the host_attest service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/host-attest", tags=["host_attest"])


@router.get("/status")
async def get_host_attest_status(user: User = Depends(require_superadmin)):
    """Return host_attest service status."""
    return success_response(
        "HOST_ATTEST.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
