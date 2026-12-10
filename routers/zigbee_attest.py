"""Sprint follow-up #28 — Wave 13 API mandate: zigbee_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zigbee-attest", tags=["zigbee_attest"])


@router.get("/status")
async def get_zigbee_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZIGBEE_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
