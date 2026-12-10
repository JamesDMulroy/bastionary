"""REST routes for the audit log service.

Read-only health/status surface for the audit subsystem. Backed by
`services.audit`. Exposes hash-chain integrity status plus a small
counts-rollup so admins can verify the audit pipeline at a glance.

Mutations (create_api_key, log_command, etc.) live elsewhere — the
audit log itself is append-only via the command pipeline. This router
is intentionally thin and follows the email.py / branding.py /
captcha.py pattern.
"""

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.audit import AuditLog
from models.user import User
from models.permission import Permission, Role, RolePermission, UserRole
from services import audit as _audit
from services import security_audit
from utils.errors import success_response

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/status")
async def get_audit_status(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_superadmin),
):
    """Return audit subsystem health: row count, hash-chain integrity, last hash.

    Verifies up to the most recent 1000 entries to keep the call cheap on
    large logs. ``ok`` is True when the chain replays cleanly from GENESIS.
    """
    total = (await db.execute(select(func.count(AuditLog.id)))).scalar_one() or 0

    integrity = await _audit.verify_audit_integrity(db, limit=1000)

    return success_response(
        "AUDIT.STATUS.GET",
        {
            "service": "audit",
            "ok": bool(integrity.get("ok")),
            "total_entries": int(total),
            "checked": integrity.get("checked", 0),
            "last_hash": integrity.get("last_hash"),
            "first_broken": integrity.get("first_broken"),
        },
    )



async def require_security_audit_reader(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    # covers: BAS-033
    # The general permission dependency grants superadmins an implicit bypass.
    # This global evidence export additionally requires a direct global grant;
    # tenant/app-scoped grants cannot unlock cross-tenant audit evidence.
    if not user.is_active or not user.is_superadmin:
        raise HTTPException(403, "Active superadmin required")
    grant = (await db.execute(
        select(Permission.id)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(
            Permission.code == "admin.audit_log.read", Permission.app_id.is_(None),
            Role.team_id.is_(None), UserRole.team_id.is_(None),
            UserRole.user_id == user.id,
        ).limit(1)
    )).scalar_one_or_none()
    if grant is None:
        raise HTTPException(403, "Explicit global audit-read grant required")
    return user


@router.get("/security/events")
async def stream_security_events(
    request_id: str | None = None,
    after_id: int | None = None,
    subject_user_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_superadmin),
    _read_capability: User = Depends(require_security_audit_reader),
):
    # covers: BAS-033
    await security_audit.record_event(
        "security_audit.exported", actor_user_id=str(user.id),
        capability="admin.audit_log.read",
    )

    async def lines():
        # covers: BAS-033
        async for entry in security_audit.iter_events(
            db, request_id=request_id, after_id=after_id,
            subject_user_id=subject_user_id,
        ):
            yield json.dumps(entry, separators=(",", ":"), ensure_ascii=True) + "\n"

    return StreamingResponse(
        lines(), media_type="application/x-ndjson",
        headers={"Content-Disposition": 'attachment; filename="security-audit.ndjson"'},
    )


@router.get("/security/verify")
async def verify_security_events(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_superadmin),
    _read_capability: User = Depends(require_security_audit_reader),
):
    # covers: BAS-033
    await security_audit.record_event(
        "security_audit.verified", actor_user_id=str(user.id),
        capability="admin.audit_log.read",
    )
    return success_response("AUDIT.SECURITY.VERIFY", await security_audit.verify_events(db))
