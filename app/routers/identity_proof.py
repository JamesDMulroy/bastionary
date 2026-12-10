"""REST routes for the identity_proof service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/identity-proof", tags=["identity_proof"])


@router.get("/status")
async def get_identity_proof_status(user: User = Depends(require_superadmin)):
    """Return identity_proof service status."""
    return success_response(
        "IDENTITY_PROOF.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
