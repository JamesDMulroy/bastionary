"""Data retention management routes (admin only)."""

import services.data_retention as retention_svc
from database import get_db
from fastapi import APIRouter, Depends
from middleware.auth import require_user
from models.user import User
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/admin/retention", tags=["admin"])


class PurgeRequest(BaseModel):
    audit_logs: bool = True
    sessions: bool = True


@router.get("/stats")
async def retention_stats(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get data retention statistics."""
    try:
        result = await retention_svc.get_retention_stats(db)
        return success_response("RETENTION.STATS", result)
    except BastionError as e:
        return error_response("RETENTION.STATS", e.code, e.message)


@router.post("/purge")
async def purge_old_data(
    body: PurgeRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Purge old data per retention policies (admin only)."""
    try:
        results = {}
        if body.audit_logs:
            results["audit_logs_purged"] = await retention_svc.purge_old_audit_logs(db)
        if body.sessions:
            results["sessions_purged"] = await retention_svc.purge_old_sessions(db)
        return success_response("RETENTION.PURGE", results)
    except BastionError as e:
        return error_response("RETENTION.PURGE", e.code, e.message)
