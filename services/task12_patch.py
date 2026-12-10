from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit import AuditLog
from models.download import Download
from models.mfa import MFARecoveryCode
from models.user import Session, User
from utils.errors import AuthError
from utils.security import hash_token


_invalidated_reset_users: dict[str, float] = {}


async def audit_search(db: AsyncSession, *, query: str | None = None, user_id: str | None = None,
                       team_id: str | None = None, command: str | None = None,
                       result: str | None = None, page: int = 1, per_page: int = 50) -> dict[str, Any]:
    stmt = select(AuditLog)
    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if team_id:
        stmt = stmt.where(AuditLog.team_id == team_id)
    if command:
        stmt = stmt.where(AuditLog.command == command)
    if result:
        stmt = stmt.where(AuditLog.result == result)
    if query:
        like = f"%{query}%"
        stmt = stmt.where(or_(AuditLog.command.ilike(like), AuditLog.error_message.ilike(like)))

    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0
    stmt = stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    rows = (await db.execute(stmt)).scalars().all()
    items = [{
        "id": row.id,
        "user_id": row.user_id,
        "team_id": row.team_id,
        "command": row.command,
        "result": row.result,
        "error_message": row.error_message,
        "ip_address": row.ip_address,
        "user_agent": row.user_agent,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    } for row in rows]
    return {"items": items, "page": page, "per_page": per_page, "total": total}


async def audit_stats(db: AsyncSession, *, days: int = 30) -> dict[str, Any]:
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
    total = (await db.execute(select(func.count(AuditLog.id)).where(AuditLog.created_at >= cutoff))).scalar() or 0
    result_rows = (await db.execute(
        select(AuditLog.result, func.count(AuditLog.id))
        .where(AuditLog.created_at >= cutoff)
        .group_by(AuditLog.result)
    )).all()
    command_rows = (await db.execute(
        select(AuditLog.command, func.count(AuditLog.id).label("n"))
        .where(AuditLog.created_at >= cutoff)
        .group_by(AuditLog.command)
        .order_by(func.count(AuditLog.id).desc())
        .limit(10)
    )).all()
    return {
        "days": days,
        "total": total,
        "by_result": [{"result": r, "count": n} for r, n in result_rows],
        "top_commands": [{"command": c, "count": n} for c, n in command_rows],
    }


async def download_presign(db: AsyncSession, *, license_id: str, expires_in: int = 900) -> dict[str, Any]:
    latest = (await db.execute(
        select(Download).where(Download.license_id == license_id).order_by(Download.created_at.desc()).limit(1)
    )).scalar_one_or_none()
    token = secrets.token_urlsafe(24)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return {
        "license_id": license_id,
        "download_id": latest.id if latest else None,
        "url": f"/api/downloads/presigned/{license_id}?token={token}",
        "expires_in": expires_in,
        "expires_at": expires_at.isoformat(),
    }


async def regenerate_mfa_recovery_codes(db: AsyncSession, *, user_id: str) -> dict[str, Any]:
    existing = (await db.execute(select(MFARecoveryCode).where(MFARecoveryCode.user_id == user_id))).scalars().all()
    for row in existing:
        await db.delete(row)
    codes = []
    for _ in range(10):
        code = f"{secrets.randbelow(10**4):04d}-{secrets.randbelow(10**4):04d}"
        row = MFARecoveryCode(user_id=user_id, code_hash=hash_token(code.strip().upper()), used=False)
        db.add(row)
        codes.append(code)
    await db.flush()
    await db.commit()
    return {"user_id": user_id, "codes": codes, "count": len(codes)}


async def export_user_data(db: AsyncSession, *, user_id: str, include_audit: bool = True, include_sessions: bool = True) -> dict[str, Any]:
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise AuthError("User not found")
    payload: dict[str, Any] = {
        "user": {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "display_name": user.display_name,
            "is_active": user.is_active,
            "email_verified": user.email_verified,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            "metadata_json": user.metadata_json,
        }
    }
    if include_sessions:
        sessions = (await db.execute(select(Session).where(Session.user_id == user_id))).scalars().all()
        payload["sessions"] = [{
            "id": s.id,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            "revoked": s.revoked,
            "device_info": s.device_info,
            "ip_address": s.ip_address,
        } for s in sessions]
    if include_audit:
        audits = (await db.execute(select(AuditLog).where(AuditLog.user_id == user_id).order_by(AuditLog.created_at.desc()).limit(500))).scalars().all()
        payload["audit"] = [{
            "id": a.id,
            "command": a.command,
            "result": a.result,
            "error_message": a.error_message,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        } for a in audits]
    return payload


async def invalidate_reset_tokens(*, user_id: str, jti: str | None = None) -> dict[str, Any]:
    now = datetime.now(timezone.utc).timestamp()
    _invalidated_reset_users[user_id] = now
    try:
        from services import auth as auth_service
        if jti:
            auth_service._used_reset_jti[jti] = now + (60 * 60) + 60
    except Exception:
        pass
    return {"user_id": user_id, "invalidated_at": now, "jti": jti}
