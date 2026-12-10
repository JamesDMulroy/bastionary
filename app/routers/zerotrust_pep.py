"""Sprint follow-up #28 — Wave 13 API mandate: zerotrust_pep status."""

from fastapi import APIRouter, Depends

from middleware.auth import require_superadmin
from utils.errors import success_response

router = APIRouter(prefix="/zerotrust-pep", tags=["zerotrust_pep"])


@router.get("/status")
async def get_zerotrust_pep_status(_user=Depends(require_superadmin)) -> dict:
    return success_response("ZEROTRUST_PEP.STATUS", {"enabled": True, "version": "0.5.0-sprint"})
