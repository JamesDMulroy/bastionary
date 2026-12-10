"""Sprint follow-up #23 — Wave 8 API mandate: social_engineering_drill status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/social-engineering-drill", tags=["social_engineering_drill"])


@router.get("/status")
async def get_social_engineering_drill_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SOCIAL_ENGINEERING_DRILL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
