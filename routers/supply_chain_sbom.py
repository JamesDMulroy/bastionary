"""Sprint follow-up #21 — Wave 6 API mandate: supply_chain_sbom status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/supply-chain-sbom", tags=["supply_chain_sbom"])


@router.get("/status")
async def get_supply_chain_sbom_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("SUPPLY_CHAIN_SBOM.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
