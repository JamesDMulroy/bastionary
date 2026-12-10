"""REST routes for the forensic_export service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/forensic-export", tags=["forensic_export"])


@router.get("/status")
async def get_forensic_export_status(user: User = Depends(require_superadmin)):
    """Return forensic_export service status."""
    return success_response(
        "FORENSIC_EXPORT.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
