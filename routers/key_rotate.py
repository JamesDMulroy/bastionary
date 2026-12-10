"""Sprint follow-up #26 — Wave 11 API mandate: key_rotate status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/key-rotate", tags=["key_rotate"])


@router.get("/status")
async def get_key_rotate_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("KEY_ROTATE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
