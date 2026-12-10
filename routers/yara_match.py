"""Sprint follow-up #28 — Wave 13 API mandate: yara_match status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/yara-match", tags=["yara_match"])


@router.get("/status")
async def get_yara_match_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("YARA_MATCH.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
