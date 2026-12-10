"""Sprint follow-up #22 — Wave 7 API mandate: phishing_filter status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/phishing-filter", tags=["phishing_filter"])


@router.get("/status")
async def get_phishing_filter_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("PHISHING_FILTER.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
