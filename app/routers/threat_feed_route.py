"""Sprint follow-up #30 — Wave 15 API mandate: threat_feed_route status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/threat-feed-route", tags=["threat_feed_route"])


@router.get("/status")
async def get_threat_feed_route_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("THREAT_FEED_ROUTE.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
