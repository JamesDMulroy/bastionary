"""SSO enforcement REST routes — enforce and query org-level SSO requirements."""

import services.sso_enforcement as sso_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/sso", tags=["sso"])


class EnforceRequest(BaseModel):
    org_id: str
    require_sso: bool = True


@router.post("/enforce")
async def enforce_sso(
    body: EnforceRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Enable or disable SSO enforcement for an organization."""
    try:
        result = await sso_svc.set_sso_enforcement(db, body.org_id, body.require_sso)
        await db.commit()
        return success_response("SSO.ENFORCE", result)
    except BastionError as e:
        return error_response("SSO.ENFORCE", e.code, e.message)
    except Exception as e:
        return error_response("SSO.ENFORCE", "INTERNAL_ERROR", internal_message("SSO.ENFORCE", e))


@router.get("/status/{org_id}")
async def sso_status(
    org_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get SSO enforcement status for an organization."""
    try:
        result = await sso_svc.get_sso_status(db, org_id)
        return success_response("SSO.STATUS", result)
    except BastionError as e:
        return error_response("SSO.STATUS", e.code, e.message)
    except Exception as e:
        return error_response("SSO.STATUS", "INTERNAL_ERROR", internal_message("SSO.STATUS", e))
