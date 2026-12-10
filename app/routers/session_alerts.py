"""Session alerts router — check and respond to suspicious session activity."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from models.user import User
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response
from services.session_alerts import check_session_anomalies, revoke_suspicious_sessions

router = APIRouter(prefix="/sessions/alerts", tags=["sessions", "security"])


@router.get("/me")
async def check_my_session_alerts(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check for suspicious activity on the current user's sessions."""
    try:
        ip = get_client_ip(request, default="127.0.0.1")
        result = await check_session_anomalies(db, user.id, ip)
        return success_response("SESSION.ALERTS.CHECK", result)
    except BastionError as e:
        return error_response("SESSION.ALERTS.CHECK", e.code, e.message)


@router.post("/me/revoke-others")
async def revoke_other_sessions(
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke all sessions except the current one (by IP)."""
    try:
        ip = get_client_ip(request, default=None)
        result = await revoke_suspicious_sessions(db, user.id, keep_ip=ip)
        return success_response("SESSION.ALERTS.REVOKE", result)
    except BastionError as e:
        return error_response("SESSION.ALERTS.REVOKE", e.code, e.message)


@router.get("/{user_id}")
async def admin_check_session_alerts(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: Check for suspicious activity on any user's sessions."""
    try:
        result = await check_session_anomalies(db, user_id, "admin-check")
        return success_response("SESSION.ALERTS.CHECK", result)
    except BastionError as e:
        return error_response("SESSION.ALERTS.CHECK", e.code, e.message)


@router.post("/{user_id}/revoke-all")
async def admin_revoke_all_sessions(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: Revoke all sessions for a user."""
    try:
        result = await revoke_suspicious_sessions(db, user_id)
        return success_response("SESSION.ALERTS.REVOKE_ALL", result)
    except BastionError as e:
        return error_response("SESSION.ALERTS.REVOKE_ALL", e.code, e.message)
