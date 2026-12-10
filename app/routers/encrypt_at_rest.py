"""Sprint follow-up #28 — Wave 13 API mandate: encrypt_at_rest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/encrypt-at-rest", tags=["encrypt_at_rest"])


@router.get("/status")
async def get_encrypt_at_rest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ENCRYPT_AT_REST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
