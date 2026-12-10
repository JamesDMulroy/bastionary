"""REST routes for the data_classify service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/data-classify", tags=["data_classify"])


@router.get("/status")
async def get_data_classify_status(user: User = Depends(require_superadmin)):
    """Return data_classify service status."""
    return success_response(
        "DATA_CLASSIFY.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
