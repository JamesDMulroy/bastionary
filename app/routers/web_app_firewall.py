"""Sprint follow-up #30 — Wave 15 API mandate: web_app_firewall status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/web-app-firewall", tags=["web_app_firewall"])


@router.get("/status")
async def get_web_app_firewall_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("WEB_APP_FIREWALL.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
