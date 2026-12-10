"""REST routes for the evidence_locker service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/evidence-locker", tags=["evidence_locker"])


@router.get("/status")
async def get_evidence_locker_status(user: User = Depends(require_superadmin)):
    """Return evidence_locker service status."""
    return success_response(
        "EVIDENCE_LOCKER.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
