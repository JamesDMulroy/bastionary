"""Admin extended routes — backup/restore, org branding, DB reset."""
import logging

from database import get_db
from fastapi import APIRouter, Depends, Query
from middleware.auth import require_superadmin
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

require_admin = require_superadmin
import services.backup as backup_svc
from models.user import User
from services.branding import branding_to_dict, get_or_create_branding, update_branding
from utils.errors import BastionError, error_response, internal_message, success_response

router = APIRouter(prefix="/admin", tags=["admin"])


class BackupCreateRequest(BaseModel):
    name: str | None = None
    notes: str | None = None


class BrandingRequest(BaseModel):
    logo_url: str | None = None
    favicon_url: str | None = None
    primary_color: str | None = None
    secondary_color: str | None = None
    company_name: str | None = None
    custom_css: str | None = None


# ── Backup endpoints ──────────────────────────────────────────────────────────


@router.post("/backup")
async def create_backup(
    body: BackupCreateRequest | None = None,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Create a database backup."""
    body = body or BackupCreateRequest()
    try:
        result = await backup_svc.create_backup(
            db,
            name=body.name,
            notes=body.notes,
            created_by=admin.id,
        )
        return success_response("ADMIN.BACKUP.CREATE", result)
    except BastionError as e:
        return error_response("ADMIN.BACKUP.CREATE", e.code, e.message)
    except Exception as e:
        return error_response("ADMIN.BACKUP.CREATE", "BACKUP_ERROR", internal_message("ADMIN.BACKUP.CREATE", e))


@router.get("/backups")
async def list_backups_route(
    limit: int = Query(50, ge=1, le=200),
    backend: str | None = Query(None),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """List all database backups."""
    try:
        backups = await backup_svc.list_backups(db, limit=limit, backend=backend)
        return success_response("ADMIN.BACKUP.LIST", {"backups": backups, "count": len(backups)})
    except BastionError as e:
        return error_response("ADMIN.BACKUP.LIST", e.code, e.message)


@router.post("/restore")
async def do_restore_backup(
    name: str = Query(..., description="Backup name to restore"),
    confirm: bool = Query(False, description="Set to true to actually restore"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Restore a database backup. Use confirm=true to actually apply."""
    try:
        result = await backup_svc.restore_backup(db, name=name, confirm=confirm)
        return success_response("ADMIN.BACKUP.RESTORE", result)
    except BastionError as e:
        return error_response("ADMIN.BACKUP.RESTORE", e.code, e.message)


@router.delete("/backups/{filename}")
async def delete_backup_route(
    filename: str,
    confirm: bool = Query(False, description="Set to true to permanently delete"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Delete a backup record and its file."""
    try:
        result = await backup_svc.delete_backup(db, name=filename, confirm=confirm)
        return success_response("ADMIN.BACKUP.DELETE", result)
    except BastionError as e:
        return error_response("ADMIN.BACKUP.DELETE", e.code, e.message)


# ── Org branding endpoints ────────────────────────────────────────────────────


@router.get("/organizations/{id}/branding")
async def get_organization_branding(
    id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Get branding configuration for an organization."""
    try:
        branding = await get_or_create_branding(db, id)
        return success_response("ADMIN.BRANDING.GET", branding_to_dict(branding))
    except BastionError as e:
        return error_response("ADMIN.BRANDING.GET", e.code, e.message)
    except Exception as e:
        return error_response("ADMIN.BRANDING.GET", "NOT_FOUND", internal_message("ADMIN.BRANDING.GET", e))


@router.put("/organizations/{id}/branding")
async def update_organization_branding_route(
    id: str,
    branding: BrandingRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Update branding configuration for an organization."""
    try:
        updates = {k: v for k, v in branding.model_dump().items() if v is not None}
        updated = await update_branding(db, id, updates)
        return success_response("ADMIN.BRANDING.UPDATE", branding_to_dict(updated))
    except BastionError as e:
        return error_response("ADMIN.BRANDING.UPDATE", e.code, e.message)
    except Exception as e:
        return error_response("ADMIN.BRANDING.UPDATE", "NOT_FOUND", internal_message("ADMIN.BRANDING.UPDATE", e))


# ── DB reset endpoint ─────────────────────────────────────────────────────────


@router.post("/reset")
async def reset_database(
    confirm: bool = Query(False, description="Must be true to actually reset"),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Reset transient data (sessions, OTP codes). Requires confirm=true.

    This is a soft reset — it does NOT drop tables or delete users or data.
    It purges sessions and OTP/magic-link tokens. The audit log is kept.
    """
    if not confirm:
        return success_response("ADMIN.RESET", {
            "status": "planned",
            "message": "Pass confirm=true to purge sessions and OTP tokens. The audit log is kept.",
        })

    try:
        results: dict[str, int] = {}

        # Purge sessions
        r = await db.execute(text("DELETE FROM sessions"))
        results["sessions_deleted"] = r.rowcount

        # The audit trail is kept: it is append-only and only the retention
        # job (AUDIT.PURGE / retention) removes entries past their age.

        # Purge magic link tokens if table exists
        try:
            r = await db.execute(text("DELETE FROM magic_link_tokens"))
            results["magic_links_deleted"] = r.rowcount
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)

        # Purge OTP tokens if table exists
        try:
            r = await db.execute(text("DELETE FROM email_otp_tokens"))
            results["otp_tokens_deleted"] = r.rowcount
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)

        await db.flush()
        return success_response("ADMIN.RESET", {"status": "completed", **results})
    except BastionError as e:
        return error_response("ADMIN.RESET", e.code, e.message)
    except Exception as e:
        return error_response("ADMIN.RESET", "RESET_ERROR", internal_message("ADMIN.RESET", e))


# ── Per-tenant rate limit admin endpoints ─────────────────────────────────────

class TenantRateLimitBody(BaseModel):
    max_requests: int
    window_seconds: int = 3600


@router.post("/tenants/{tenant_id}/rate-limit", tags=["admin"])
async def set_tenant_rate_limit_endpoint(
    tenant_id: str,
    body: TenantRateLimitBody,
    _admin=Depends(require_admin),
):
    from middleware.rate_limiter import set_tenant_rate_limit
    set_tenant_rate_limit(tenant_id, body.max_requests, body.window_seconds)
    return success_response("ADMIN.TENANT_RATE_LIMIT_SET", {
        "tenant_id": tenant_id,
        "max_requests": body.max_requests,
        "window_seconds": body.window_seconds,
    })


@router.delete("/tenants/{tenant_id}/rate-limit", tags=["admin"])
async def clear_tenant_rate_limit_endpoint(
    tenant_id: str,
    _admin=Depends(require_admin),
):
    from middleware.rate_limiter import clear_tenant_rate_limit
    clear_tenant_rate_limit(tenant_id)
    return success_response("ADMIN.TENANT_RATE_LIMIT_CLEARED", {"tenant_id": tenant_id})


# ── IP Blocklist Management ──────────────────────────────────────────────────

class IPBlockRequest(BaseModel):
    ip: str

@router.post("/ip-blocklist", tags=["admin"], summary="Block an IP address")
async def block_ip_endpoint(body: IPBlockRequest, _admin=Depends(require_admin)):
    from middleware.rate_limiter import block_ip
    block_ip(body.ip)
    return success_response(data={"blocked": body.ip})

@router.delete("/ip-blocklist/{ip}", tags=["admin"], summary="Unblock an IP address")
async def unblock_ip_endpoint(ip: str, _admin=Depends(require_admin)):
    from middleware.rate_limiter import unblock_ip
    unblock_ip(ip)
    return success_response(data={"unblocked": ip})

@router.get("/ip-blocklist", tags=["admin"], summary="List blocked IPs")
async def list_blocked_ips_endpoint(_admin=Depends(require_admin)):
    from middleware.rate_limiter import get_blocked_ips
    return success_response(data={"blocked_ips": get_blocked_ips()})

@router.post("/ip-allowlist", tags=["admin"], summary="Allowlist an IP (bypass blocks)")
async def allowlist_ip_endpoint(body: IPBlockRequest, _admin=Depends(require_admin)):
    from middleware.rate_limiter import allowlist_ip
    allowlist_ip(body.ip)
    return success_response(data={"allowlisted": body.ip})
