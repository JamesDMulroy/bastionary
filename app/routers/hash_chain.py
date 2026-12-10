"""Sprint follow-up #22 — Wave 7 API mandate: hash_chain status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/hash-chain", tags=["hash_chain"])


@router.get("/status")
async def get_hash_chain_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("HASH_CHAIN.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
