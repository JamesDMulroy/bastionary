"""Login history routes — query recent login events and suspicious activity."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user as require_auth
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response
import services.login_history as history_svc

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("/history")
async def get_login_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """Get recent login history for the authenticated user."""
    try:
        entries = await history_svc.get_login_history(db, user.id, limit, offset)
        return success_response("SESSION.HISTORY", {
            "entries": entries,
            "count": len(entries),
        })
    except BastionError as e:
        return error_response("SESSION.HISTORY", e.code, e.message)


@router.get("/suspicious")
async def check_suspicious_activity(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_auth),
):
    """Check for suspicious login patterns for the authenticated user."""
    try:
        current_ip = get_client_ip(request, default="")
        current_ua = request.headers.get("user-agent", "")
        result = await history_svc.detect_suspicious_login(
            db, user.id, current_ip, current_ua
        )
        return success_response("SESSION.SUSPICIOUS_CHECK", result)
    except BastionError as e:
        return error_response("SESSION.SUSPICIOUS_CHECK", e.code, e.message)
