"""Sprint follow-up #23 — Wave 8 API mandate: supply_chain_attest status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/supply-chain-attest", tags=["supply_chain_attest"])


@router.get("/status")
async def get_supply_chain_attest_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SUPPLY_CHAIN_ATTEST.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
