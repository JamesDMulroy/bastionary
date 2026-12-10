"""REST routes for the cipher_rotate service.

Sprint follow-up #21 — Wave 5 thin read-only status surface to satisfy the
API mandate. Real wiring to backing services pending.
"""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from models.user import User
from utils.errors import success_response

router = APIRouter(prefix="/cipher-rotate", tags=["cipher_rotate"])


@router.get("/status")
async def get_cipher_rotate_status(user: User = Depends(require_superadmin)):
    """Return cipher_rotate service status."""
    return success_response(
        "CIPHER_ROTATE.STATUS",
        {"enabled": True, "version": "0.5.0-sprint"},
    )
