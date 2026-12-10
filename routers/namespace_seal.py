"""REST routes for the namespace_seal service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/namespace-seal", tags=["namespace_seal"])


@router.get("/status")
async def get_namespace_seal_status(user: User = Depends(require_superadmin)):
    """Return namespace_seal service status."""
    return success_response(
        "NAMESPACE_SEAL.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
