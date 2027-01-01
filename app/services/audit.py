"""Audit service — log writing, listing, export, API key management."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from models.audit import ApiKey, AuditLog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from utils.errors import NotFoundError, ValidationError
from utils.security import generate_api_key, verify_api_key

# Bound the in-memory size of a single audit export / integrity scan (NXT-37).
AUDIT_EXPORT_MAX_ROWS = 100_000
AUDIT_VERIFY_BATCH = 5_000

SENSITIVE_FIELDS = {
    "password", "current_password", "new_password", "token", "refresh_token",
    "api_key", "secret", "client_secret", "webhook_secret", "totp_secret",
    "mfa_secret", "private_key", "otp", "backup_code", "recovery_code",
    "private_key_pem", "connection_url", "database_url", "dsn",
    "smtp_password", "passphrase", "client_assertion", "code_verifier",
}

# Suffixes that always indicate a secret value regardless of the exact key
# name, so future params are redacted by default. NOTE: bare "code" is
# intentionally NOT redacted (permission/role commands log non-secret
# permission codes that SOC2 audit needs); only "*_code" backup/recovery
# style keys are caught here.
_SENSITIVE_SUFFIXES = ("_secret", "_password", "_token", "_code", "_pem", "_key", "_passphrase")

# Commands whose bare "code" parameter is a one-time code or an OAuth
# authorization code, not a permission code.
# Commands whose "message" is free text from an anonymous sender, which may
# hold a pasted key; it is kept, scrubbed, in its own table, not in the audit log.
_FREE_TEXT_COMMANDS = ("FEEDBACK.SUBMIT",)

_ONE_TIME_CODE_PREFIXES = ("AUTH.", "MFA.", "SMS.", "OIDC.", "OAUTH.", "RECOVERY.", "EMAIL_OTP.", "MAGIC.")


def _is_sensitive(key: str, command: str = "") -> bool:
    k = str(key).lower()
    if k in ("public_key", "public_key_pem"):
        return False
    if k in SENSITIVE_FIELDS or k.endswith(_SENSITIVE_SUFFIXES):
        return True
    if k == "message" and command.upper() in _FREE_TEXT_COMMANDS:
        return True
    return k == "code" and command.upper().startswith(_ONE_TIME_CODE_PREFIXES)


def redact_params(value, command: str = "", _depth: int = 0):
    """Copy ``value`` with every secret-named key masked, at any nesting depth.
    A URL that carries credentials (``scheme://user:pass@host``) is masked too."""
    if _depth > 8:
        return "***"
    if isinstance(value, dict):
        return {k: "***" if _is_sensitive(k, command) else redact_params(v, command, _depth + 1)
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_params(v, command, _depth + 1) for v in value]
    if isinstance(value, str) and "://" in value and "@" in value.split("://", 1)[1].split("/", 1)[0]:
        return "***"
    return value

# Throttle interval for ApiKey.last_used_at writes (C9). Without this, every
# API-key-authenticated request issued a DB write; we now only persist a new
# timestamp when the stored value is missing or older than this window, cutting
# write load while keeping last_used_at approximately accurate.
_API_KEY_LAST_USED_THROTTLE_SECONDS = 60


async def _get_previous_integrity_hash(db: AsyncSession) -> str:
    row = (
        await db.execute(
            select(AuditLog.integrity_hash)
            .where(AuditLog.integrity_hash.is_not(None))
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return row or "GENESIS"


def _compute_integrity_hash(*, prev_hash: str, row_id: str, command: str, result: str, created_at) -> str:
    ts = created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at)
    return sha256(f"{prev_hash}|{row_id}|{command}|{result}|{ts}".encode()).hexdigest()


async def log_command(db: AsyncSession, command: str, result: str,
                      user_id: str | None = None, team_id: str | None = None,
                      params: dict | None = None, error_message: str | None = None,
                      ip_address: str | None = None,
                      user_agent: str | None = None,
                      target_type: str | None = None,
                      target_id: str | None = None,
                      correlation_id: str | None = None) -> AuditLog:
    safe_params = None
    if params:
        safe_params = redact_params(params, command or "")

    if correlation_id is None:
        from utils.request_id import current_request_id
        correlation_id = current_request_id()
    prev_hash = await _get_previous_integrity_hash(db)
    entry = AuditLog(
        user_id=user_id, team_id=team_id, command=command, result=result,
        params=safe_params, error_message=error_message,
        ip_address=ip_address, user_agent=user_agent,
        correlation_id=correlation_id,
        target_type=target_type, target_id=None if target_id is None else str(target_id)[:64],
    )
    db.add(entry)
    await db.flush()
    entry.integrity_hash = _compute_integrity_hash(
        prev_hash=prev_hash,
        row_id=entry.id,
        command=entry.command,
        result=entry.result,
        created_at=entry.created_at,
    )
    await db.flush()
    try:
        from services.compliance import stream_audit_entry
        await stream_audit_entry(db, entry)
    except Exception:
        import logging
        logging.getLogger("bastion.audit").exception("audit_stream_error")
    return entry


async def list_audit(db: AsyncSession, team_id: str | None = None,
                     user_id: str | None = None, command: str | None = None,
                     result: str | None = None,
                     page: int = 1, per_page: int = 50) -> dict:
    page = max(int(page), 1)
    per_page = min(max(int(per_page), 1), 200)

    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))

    if team_id:
        stmt = stmt.where(AuditLog.team_id == team_id)
        count_stmt = count_stmt.where(AuditLog.team_id == team_id)
    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
        count_stmt = count_stmt.where(AuditLog.user_id == user_id)
    if command:
        stmt = stmt.where(AuditLog.command == command)
        count_stmt = count_stmt.where(AuditLog.command == command)
    if result:
        stmt = stmt.where(AuditLog.result == result)
        count_stmt = count_stmt.where(AuditLog.result == result)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    stmt = stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result_rows = await db.execute(stmt)
    logs = result_rows.scalars().all()

    items = [
        {
            "id": log.id, "user_id": log.user_id, "team_id": log.team_id,
            "command": log.command, "result": log.result,
            "error_message": log.error_message, "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]
    return {"items": items, "total": total, "page": page, "per_page": per_page}


async def export_audit(db: AsyncSession, team_id: str | None = None,
                       start_date: str | None = None, end_date: str | None = None,
                       format: str = "json") -> str:
    stmt = select(AuditLog)
    if team_id:
        stmt = stmt.where(AuditLog.team_id == team_id)
    if start_date:
        try:
            stmt = stmt.where(AuditLog.created_at >= datetime.fromisoformat(start_date))
        except (ValueError, TypeError):
            raise ValidationError("Invalid start_date format (expected ISO 8601)")
    if end_date:
        try:
            stmt = stmt.where(AuditLog.created_at <= datetime.fromisoformat(end_date))
        except (ValueError, TypeError):
            raise ValidationError("Invalid end_date format (expected ISO 8601)")

    # Perf/safety (NXT-37): bound the in-memory result. Rather than silently
    # truncating audit rows (a completeness hazard), fetch cap+1 and refuse an
    # over-cap export with a clear instruction to narrow the date window.
    stmt = stmt.order_by(AuditLog.created_at.desc()).limit(AUDIT_EXPORT_MAX_ROWS + 1)
    result = await db.execute(stmt)
    logs = result.scalars().all()
    if len(logs) > AUDIT_EXPORT_MAX_ROWS:
        raise ValidationError(
            f"Export matches more than {AUDIT_EXPORT_MAX_ROWS} audit rows; "
            "narrow the range with start_date/end_date and export in windows."
        )

    entries = [
        {
            "id": log.id, "user_id": log.user_id, "command": log.command,
            "result": log.result, "error_message": log.error_message,
            "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]

    if format == "csv":
        header = "id,user_id,command,result,error_message,created_at"
        rows = [header] + [
            f"{e['id']},{e['user_id']},{e['command']},{e['result']},"
            f"{e['error_message'] or ''},{e['created_at']}"
            for e in entries
        ]
        return "\n".join(rows)

    return json.dumps(entries, indent=2)


async def verify_audit_integrity(db: AsyncSession, *, limit: int | None = None) -> dict:
    # Perf/safety (NXT-37): walk the hash chain in fixed-size batches instead of
    # loading the entire audit_log into memory at once. Order and chain semantics
    # are identical to the single-query version; only memory is bounded.
    prev_hash = "GENESIS"
    checked = 0
    broken = None
    offset = 0
    while True:
        batch_size = AUDIT_VERIFY_BATCH
        if limit is not None:
            remaining = limit - checked
            if remaining <= 0:
                break
            batch_size = min(batch_size, remaining)
        stmt = (
            select(AuditLog)
            .order_by(AuditLog.created_at.asc(), AuditLog.id.asc())
            .offset(offset)
            .limit(batch_size)
        )
        rows = (await db.execute(stmt)).scalars().all()
        if not rows:
            break
        for row in rows:
            expected = _compute_integrity_hash(
                prev_hash=prev_hash,
                row_id=row.id,
                command=row.command,
                result=row.result,
                created_at=row.created_at,
            )
            checked += 1
            if row.integrity_hash != expected:
                broken = {
                    "id": row.id,
                    "command": row.command,
                    "created_at": row.created_at.isoformat() if row.created_at else None,
                    "expected": expected,
                    "actual": row.integrity_hash,
                }
                break
            prev_hash = row.integrity_hash or prev_hash
        if broken is not None or len(rows) < batch_size:
            break
        offset += len(rows)
    return {
        "ok": broken is None,
        "checked": checked,
        "first_broken": broken,
        "last_hash": prev_hash if checked else None,
    }


async def create_api_key(db: AsyncSession, user_id: str, name: str,
                         scopes: list[str] | None = None,
                         team_id: str | None = None,
                         expires_in_days: int | None = None) -> dict:
    full_key, prefix, key_hash = generate_api_key()
    expires_at = ((datetime.now(UTC) + timedelta(days=expires_in_days)).replace(tzinfo=None)
                  if expires_in_days else None)

    api_key = ApiKey(
        user_id=user_id, key_prefix=prefix, key_hash=key_hash,
        name=name, scopes=scopes or [], team_id=team_id,
        expires_at=expires_at,
    )
    db.add(api_key)
    await db.flush()
    return {"key": full_key, "key_id": api_key.id, "prefix": prefix}


async def revoke_api_key(db: AsyncSession, key_id: str, user_id: str) -> None:
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id))
    key = result.scalar_one_or_none()
    if not key:
        raise NotFoundError("ApiKey", key_id)
    if key.user_id != user_id:
        raise NotFoundError("ApiKey", key_id)
    key.is_active = False
    await db.flush()


async def list_api_keys(db: AsyncSession, user_id: str,
                        team_id: str | None = None,
                        page: int = 1, per_page: int = 50) -> dict:
    stmt = select(ApiKey).where(ApiKey.user_id == user_id, ApiKey.is_active == True)
    if team_id:
        stmt = stmt.where(ApiKey.team_id == team_id)

    total_result = await db.execute(
        select(func.count(ApiKey.id)).where(ApiKey.user_id == user_id, ApiKey.is_active == True)
    )
    total = total_result.scalar()

    result = await db.execute(stmt.offset((page - 1) * per_page).limit(per_page))
    keys = result.scalars().all()

    items = [
        {
            "id": k.id, "name": k.name, "key_prefix": k.key_prefix,
            "scopes": k.scopes, "team_id": k.team_id,
            "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            "expires_at": k.expires_at.isoformat() if k.expires_at else None,
            "created_at": k.created_at.isoformat(),
        }
        for k in keys
    ]
    return {"items": items, "total": total, "page": page, "per_page": per_page}


async def validate_api_key(db: AsyncSession, raw_key: str) -> dict | None:
    prefix = raw_key[:8]
    result = await db.execute(
        select(ApiKey).where(ApiKey.key_prefix == prefix, ApiKey.is_active == True)
    )
    keys = result.scalars().all()

    now_naive = datetime.now(UTC).replace(tzinfo=None)
    for key in keys:
        if verify_api_key(raw_key, key.key_hash):
            if key.expires_at and key.expires_at < now_naive:
                return None
            # Throttle last_used_at writes (C9): only persist when missing or
            # stale by more than the throttle window, to avoid a DB write per call.
            last_used = key.last_used_at
            if (last_used is None
                    or (now_naive - last_used).total_seconds() >= _API_KEY_LAST_USED_THROTTLE_SECONDS):
                key.last_used_at = now_naive
                await db.flush()
            return {"user_id": key.user_id, "team_id": key.team_id, "scopes": key.scopes,
                    "key_id": str(key.id)}

    return None
