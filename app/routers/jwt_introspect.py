"""Sprint follow-up #24 — Wave 9 API mandate: jwt_introspect status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/jwt-introspect", tags=["jwt_introspect"])


@router.get("/status")
async def get_jwt_introspect_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("JWT_INTROSPECT.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
