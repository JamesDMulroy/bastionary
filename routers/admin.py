"""Admin dashboard endpoints: user management, impersonation, audit log."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from database import get_db
from middleware.auth import require_superadmin
from models.user import User, Session
from models.license import License
from models.audit import AuditLog
from utils.errors import BastionError, error_response, success_response, NotFoundError
from services.audit import verify_audit_integrity
from services.compliance import (
    create_audit_stream_target, delete_audit_stream_target, list_audit_stream_targets,
    test_audit_stream_target,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# -- 1. GET /admin/users — paginated user list with search/filter ---------------

@router.get("/users")
async def admin_list_users(
    page: int = Query(1, ge=1),
    per_page: int = Query(25, ge=1, le=100),
    search: str | None = Query(None, description="Search email or username"),
    status: str | None = Query(None, description="active, inactive, or all"),
    created_after: str | None = Query(None, description="ISO datetime lower bound"),
    created_before: str | None = Query(None, description="ISO datetime upper bound"),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        q = select(User)
        count_q = select(func.count(User.id))

        # Search filter
        if search:
            _s = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{_s}%"
            filt = or_(User.email.ilike(pattern, escape="\\"), User.username.ilike(pattern, escape="\\"))
            q = q.where(filt)
            count_q = count_q.where(filt)

        # Status filter
        if status == "active":
            q = q.where(User.is_active == True)
            count_q = count_q.where(User.is_active == True)
        elif status == "inactive":
            q = q.where(User.is_active == False)
            count_q = count_q.where(User.is_active == False)

        # Date range
        if created_after:
            dt = datetime.fromisoformat(created_after.replace("Z", "+00:00"))
            q = q.where(User.created_at >= dt)
            count_q = count_q.where(User.created_at >= dt)
        if created_before:
            dt = datetime.fromisoformat(created_before.replace("Z", "+00:00"))
            q = q.where(User.created_at <= dt)
            count_q = count_q.where(User.created_at <= dt)

        total = (await db.execute(count_q)).scalar() or 0
        offset = (page - 1) * per_page
        q = q.order_by(User.created_at.desc()).offset(offset).limit(per_page)
        rows = (await db.execute(q)).scalars().all()

        users = [
            {
                "id": u.id,
                "email": u.email,
                "username": u.username,
                "display_name": u.display_name,
                "is_active": u.is_active,
                "is_superadmin": u.is_superadmin,
                "email_verified": u.email_verified,
                "mfa_enabled": u.mfa_enabled,
                "oauth_provider": u.oauth_provider,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in rows
        ]

        return success_response("ADMIN.USERS.LIST", {
            "users": users,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        })
    except BastionError as e:
        return error_response("ADMIN.USERS.LIST", e.code, e.message)


# -- 2. GET /admin/users/{id} — detailed user profile --------------------------

@router.get("/users/{user_id}")
async def admin_get_user(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
        if not target:
            raise NotFoundError("User", user_id)

        # Sessions
        sessions_q = (
            select(Session)
            .where(Session.user_id == user_id)
            .order_by(Session.created_at.desc())
            .limit(50)
        )
        sessions = (await db.execute(sessions_q)).scalars().all()
        session_data = [
            {
                "id": s.id,
                "device_info": s.device_info,
                "ip_address": s.ip_address,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "expires_at": s.expires_at.isoformat() if s.expires_at else None,
                "revoked": s.revoked,
            }
            for s in sessions
        ]

        # Licenses
        licenses_q = (
            select(License)
            .where(License.user_id == user_id)
            .order_by(License.created_at.desc())
        )
        licenses = (await db.execute(licenses_q)).scalars().all()
        license_data = [
            {
                "id": lic.id,
                "app_id": lic.app_id,
                "tier": lic.tier,
                "status": lic.status,
                "purchase_type": lic.purchase_type,
                "activation_count": lic.activation_count,
                "max_activations": lic.max_activations,
                "created_at": lic.created_at.isoformat() if lic.created_at else None,
                "expires_at": lic.expires_at.isoformat() if lic.expires_at else None,
            }
            for lic in licenses
        ]

        # Login history (audit log entries for this user)
        login_q = (
            select(AuditLog)
            .where(AuditLog.user_id == user_id, AuditLog.command.in_(["AUTH.LOGIN", "AUTH.REFRESH", "AUTH.REGISTER"]))
            .order_by(AuditLog.created_at.desc())
            .limit(50)
        )
        logins = (await db.execute(login_q)).scalars().all()
        login_data = [
            {
                "id": entry.id,
                "command": entry.command,
                "result": entry.result,
                "ip_address": entry.ip_address,
                "user_agent": entry.user_agent,
                "created_at": entry.created_at.isoformat() if entry.created_at else None,
            }
            for entry in logins
        ]

        return success_response("ADMIN.USERS.GET", {
            "user": {
                "id": target.id,
                "email": target.email,
                "username": target.username,
                "display_name": target.display_name,
                "avatar_url": target.avatar_url,
                "is_active": target.is_active,
                "is_superadmin": target.is_superadmin,
                "email_verified": target.email_verified,
                "mfa_enabled": target.mfa_enabled,
                "oauth_provider": target.oauth_provider,
                "oauth_id": target.oauth_id,
                "created_at": target.created_at.isoformat() if target.created_at else None,
                "updated_at": target.updated_at.isoformat() if target.updated_at else None,
            },
            "sessions": session_data,
            "licenses": license_data,
            "login_history": login_data,
        })
    except BastionError as e:
        return error_response("ADMIN.USERS.GET", e.code, e.message)


# -- 3. Impersonation -----------------------------------------------------------
#
# The legacy POST /admin/users/{id}/impersonate route was removed because it
# bypassed the ImpersonationToken registry (services/impersonation.py) and
# therefore could not be revoked. The supported entry point is now:
#     POST /admin/impersonate/{user_id}        (routers/impersonation.py)
#     POST /admin/impersonate/end              (routers/impersonation.py)
# Tokens issued by the registry path are bound to a DB row and revocation via
# end_impersonation is enforced on every request by middleware/auth.get_current_user.


# -- 4. GET /admin/audit-log — paginated audit log with filters ----------------

@router.get("/audit-log")
async def admin_audit_log(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    user_id: str | None = Query(None, description="Filter by user ID"),
    action: str | None = Query(None, description="Filter by command/action"),
    result_filter: str | None = Query(None, alias="result", description="success, error, or denied"),
    start: str | None = Query(None, description="ISO datetime lower bound"),
    end: str | None = Query(None, description="ISO datetime upper bound"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        q = select(AuditLog)
        count_q = select(func.count(AuditLog.id))

        if user_id:
            q = q.where(AuditLog.user_id == user_id)
            count_q = count_q.where(AuditLog.user_id == user_id)

        if action:
            _a = action.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            pattern = f"%{_a}%"
            q = q.where(AuditLog.command.ilike(pattern, escape="\\"))
            count_q = count_q.where(AuditLog.command.ilike(pattern, escape="\\"))

        if result_filter:
            q = q.where(AuditLog.result == result_filter)
            count_q = count_q.where(AuditLog.result == result_filter)

        if start:
            dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
            q = q.where(AuditLog.created_at >= dt)
            count_q = count_q.where(AuditLog.created_at >= dt)
        if end:
            dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
            q = q.where(AuditLog.created_at <= dt)
            count_q = count_q.where(AuditLog.created_at <= dt)

        total = (await db.execute(count_q)).scalar() or 0
        offset = (page - 1) * per_page
        q = q.order_by(AuditLog.created_at.desc()).offset(offset).limit(per_page)
        rows = (await db.execute(q)).scalars().all()

        entries = [
            {
                "id": e.id,
                "user_id": e.user_id,
                "team_id": e.team_id,
                "command": e.command,
                "params": e.params,
                "result": e.result,
                "error_message": e.error_message,
                "ip_address": e.ip_address,
                "user_agent": e.user_agent,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in rows
        ]

        return success_response("ADMIN.AUDIT_LOG", {
            "entries": entries,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": (total + per_page - 1) // per_page,
        })
    except BastionError as e:
        return error_response("ADMIN.AUDIT_LOG", e.code, e.message)


# -- GET /admin/dashboard — summary stats for admin UI -----------------------

@router.get("/dashboard")
async def admin_dashboard(
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Return summary counts for the admin dashboard.

    Includes: total users, active sessions, active licenses, new users (30d),
    error events (30d), and top-level health indicators.
    """
    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        thirty_days_ago = now - timedelta(days=30)

        # User counts
        total_users = (await db.execute(select(func.count(User.id)))).scalar() or 0
        active_users = (await db.execute(
            select(func.count(User.id)).where(User.is_active == True)
        )).scalar() or 0
        new_users_30d = (await db.execute(
            select(func.count(User.id)).where(User.created_at >= thirty_days_ago)
        )).scalar() or 0

        # Session counts
        try:
            active_sessions = (await db.execute(
                select(func.count(Session.id)).where(
                    Session.revoked == False,
                    Session.expires_at > now,
                )
            )).scalar() or 0
        except Exception:
            active_sessions = 0

        # License counts
        active_licenses = (await db.execute(
            select(func.count(License.id)).where(License.status == "active")
        )).scalar() or 0
        trial_licenses = (await db.execute(
            select(func.count(License.id)).where(
                License.is_trial == True, License.status == "active"
            )
        )).scalar() or 0
        expired_licenses = (await db.execute(
            select(func.count(License.id)).where(License.status == "expired")
        )).scalar() or 0

        # Audit: error events (last 30d)
        try:
            error_events_30d = (await db.execute(
                select(func.count(AuditLog.id)).where(
                    AuditLog.result == "error",
                    AuditLog.created_at >= thirty_days_ago,
                )
            )).scalar() or 0
            total_commands_30d = (await db.execute(
                select(func.count(AuditLog.id)).where(
                    AuditLog.created_at >= thirty_days_ago,
                )
            )).scalar() or 0
        except Exception:
            error_events_30d = 0
            total_commands_30d = 0

        return success_response("ADMIN.GET_DASHBOARD_STATS", {
            "users": {
                "total": total_users,
                "active": active_users,
                "inactive": total_users - active_users,
                "new_30d": new_users_30d,
            },
            "sessions": {
                "active": active_sessions,
            },
            "licenses": {
                "active": active_licenses,
                "trial": trial_licenses,
                "expired": expired_licenses,
            },
            "audit": {
                "total_commands_30d": total_commands_30d,
                "error_events_30d": error_events_30d,
                "error_rate_pct": round(
                    (error_events_30d / total_commands_30d * 100) if total_commands_30d else 0.0, 2
                ),
            },
            "generated_at": now.isoformat(),
        })
    except BastionError as e:
        return error_response("ADMIN.GET_DASHBOARD_STATS", e.code, e.message)
    except Exception as e:
        return error_response("ADMIN.GET_DASHBOARD_STATS", "INTERNAL_ERROR", str(e))


@router.get("/audit-log/integrity")
async def admin_audit_integrity(
    limit: int | None = Query(None, ge=1, le=100000),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await verify_audit_integrity(db, limit=limit)
    return success_response("ADMIN.AUDIT_INTEGRITY", result)


@router.get("/audit-streams")
async def admin_list_audit_streams(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    targets = await list_audit_stream_targets(db)
    return success_response("ADMIN.AUDIT_STREAMS.LIST", {"targets": targets, "count": len(targets)})


@router.post("/audit-streams")
async def admin_create_audit_stream(
    body: dict,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    target = await create_audit_stream_target(db, **body)
    return success_response("ADMIN.AUDIT_STREAMS.CREATE", target)


@router.post("/audit-streams/{name}/test")
async def admin_test_audit_stream(
    name: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await test_audit_stream_target(db, name)
    return success_response("ADMIN.AUDIT_STREAMS.TEST", result)


@router.delete("/audit-streams/{name}")
async def admin_delete_audit_stream(
    name: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await delete_audit_stream_target(db, name)
    return success_response("ADMIN.AUDIT_STREAMS.DELETE", result)
