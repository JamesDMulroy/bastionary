from __future__ import annotations

import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from models.audit import AuditLog
from models.license import License
from models.mfa import MFARecoveryCode
from models.product import Product
from models.user import Session, User
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import AuthError, NotFoundError
from utils.security import hash_token
from utils.sql_like import LIKE_ESCAPE, escape_like

from config import get_settings
from services import download_links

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
        like = f"%{escape_like(query)}%"
        stmt = stmt.where(or_(AuditLog.command.ilike(like, escape=LIKE_ESCAPE), AuditLog.error_message.ilike(like, escape=LIKE_ESCAPE)))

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
    cutoff = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=days)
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


async def download_presign(db: AsyncSession, *, user: User, license_id: str,
                           expires_in: int = download_links.MAX_LINK_TTL_SECONDS) -> dict[str, Any]:
    """DOWNLOAD.PRESIGN: single-use signed serve URL (<= 5 min) for the caller's own active licence."""
    lic = (await db.execute(select(License).where(
        License.id == license_id, License.user_id == user.id, License.status == "active",
    ))).scalar_one_or_none()
    if lic is None:
        raise NotFoundError("License", license_id)
    product = (await db.execute(select(Product).where(Product.app_id == lic.app_id))).scalars().first()
    if product is None:
        raise NotFoundError("Product", f"for license {license_id}")
    settings = get_settings()
    link = await download_links.issue_link(
        db, base_url=settings.app_url, secret=settings.jwt_secret, license_id=lic.id,
        product_id=product.id, user_id=user.id, ttl_seconds=expires_in)
    return {"license_id": lic.id, "product_id": product.id, **link}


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
    now = datetime.now(UTC).timestamp()
    _invalidated_reset_users[user_id] = now
    try:
        from services import auth as auth_service
        if jti:
            auth_service._used_reset_jti[jti] = now + (60 * 60) + 60
    except Exception:
        logging.getLogger(__name__).debug("ignored error", exc_info=True)
    return {"user_id": user_id, "invalidated_at": now, "jti": jti}
