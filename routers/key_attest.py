"""REST routes for the key_attest service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/key-attest", tags=["key_attest"])


@router.get("/status")
async def get_key_attest_status(user: User = Depends(require_superadmin)):
    """Return key_attest service status."""
    return success_response(
        "KEY_ATTEST.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
