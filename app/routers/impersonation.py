"""User impersonation REST routes — admin-only."""

import services.impersonation as imp_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_superadmin
from models.user import User
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/admin/impersonate", tags=["admin"])


class EndImpersonationRequest(BaseModel):
    impersonation_id: str


# Fixed paths are declared before "/{user_id}" so they are not captured by it.
@router.post("/end")
async def end_impersonation(
    body: EndImpersonationRequest,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """End an active impersonation session."""
    try:
        result = await imp_svc.end_impersonation(db, body.impersonation_id)
        await db.commit()
        return success_response("USER.IMPERSONATE.END", result)
    except BastionError as e:
        return error_response("USER.IMPERSONATE.END", e.code, e.message)
    except Exception:
        return error_response("USER.IMPERSONATE.END", "INTERNAL_ERROR", "Internal error")


@router.get("/status")
async def impersonation_status(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List recent impersonation sessions for the current admin."""
    try:
        result = await imp_svc.get_impersonation_status(db, user.id)
        return success_response("USER.IMPERSONATE.STATUS", result)
    except BastionError as e:
        return error_response("USER.IMPERSONATE.STATUS", e.code, e.message)
    except Exception:
        return error_response("USER.IMPERSONATE.STATUS", "INTERNAL_ERROR", "Internal error")


@router.post("/{user_id}")
async def start_impersonation(
    user_id: str,
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a short-lived impersonation token for the target user."""
    try:
        result = await imp_svc.create_impersonation_token(db, user.id, user_id)
        await db.commit()
        return success_response("USER.IMPERSONATE", result)
    except BastionError as e:
        return error_response("USER.IMPERSONATE", e.code, e.message)
    except Exception:
        return error_response("USER.IMPERSONATE", "INTERNAL_ERROR", "Internal error")
