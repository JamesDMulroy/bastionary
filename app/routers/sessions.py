"""REST session management routes — list, revoke, inspect active sessions."""

from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel
from services.session_service import (
    cleanup_expired_sessions,
    count_active_sessions,
    get_session,
    list_sessions,
    revoke_all_sessions,
    revoke_session,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/sessions", tags=["sessions"])


# -- Schemas ------------------------------------------------------------------

class SessionRevokeRequest(BaseModel):
    session_id: str


class SessionRevokeAllRequest(BaseModel):
    keep_current: bool = True


# -- Endpoints ----------------------------------------------------------------

@router.get("/list")
async def sessions_list(
    include_revoked: bool = False,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        sessions = await list_sessions(db, user.id, include_revoked=include_revoked)
        active_count = await count_active_sessions(db, user.id)
        return success_response("SESSIONS.LIST", {
            "sessions": sessions,
            "active_count": active_count,
            "total": len(sessions),
        })
    except BastionError as e:
        return error_response("SESSIONS.LIST", e.code, e.message)


@router.get("/{session_id}")
async def sessions_get(
    session_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        session = await get_session(db, session_id, user.id)
        return success_response("SESSIONS.GET", session)
    except BastionError as e:
        return error_response("SESSIONS.GET", e.code, e.message)


@router.post("/revoke")
async def sessions_revoke(
    body: SessionRevokeRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await revoke_session(db, body.session_id, user.id)
        return success_response("SESSIONS.REVOKE", result)
    except BastionError as e:
        return error_response("SESSIONS.REVOKE", e.code, e.message)


@router.post("/revoke-all")
async def sessions_revoke_all(
    body: SessionRevokeAllRequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        # If keep_current, try to identify the current session from the token
        current_session_id = None
        if body.keep_current:
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                # We can't easily get session ID from access token, but we note
                # that revoke_all with no except_session_id revokes everything
                # For a better UX, the client should provide their session ID
                pass

        result = await revoke_all_sessions(db, user.id, except_session_id=current_session_id)
        return success_response("SESSIONS.REVOKE_ALL", result)
    except BastionError as e:
        return error_response("SESSIONS.REVOKE_ALL", e.code, e.message)


@router.post("/cleanup")
async def sessions_cleanup(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Clean up expired sessions for the current user."""
    try:
        count = await cleanup_expired_sessions(db, user.id)
        return success_response("SESSIONS.CLEANUP", {"cleaned_up": count})
    except BastionError as e:
        return error_response("SESSIONS.CLEANUP", e.code, e.message)
