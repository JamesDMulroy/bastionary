"""SOC 2 CC8 — Configuration change audit trail.

Every CONFIG.* command execution is logged here with before/after values.
Provides auditors an immutable record of who changed what setting and when.
"""

import hashlib
import uuid
from datetime import UTC, datetime

from database import Base
from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.ext.asyncio import AsyncSession
from utils.sql_like import LIKE_ESCAPE, escape_like


class ConfigAuditLog(Base):
    """Immutable record of configuration changes."""
    __tablename__ = "config_audit_log"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=True, index=True)
    command = Column(String(128), nullable=False, index=True)   # CONFIG.SET_SMTP, etc.
    key = Column(String(256), nullable=True)                    # specific setting changed
    before_value = Column(Text, nullable=True)                  # redacted if sensitive
    after_value = Column(Text, nullable=True)                   # redacted if sensitive
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(512), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), index=True)


_SENSITIVE_KEYS = frozenset({
    "password", "secret", "key", "token", "api_key", "webhook_secret",
    "client_secret", "auth_token", "private_key",
})


def _redact(key: str, value) -> str:
    """Mask sensitive values; show type/length for diagnostics."""
    if value is None:
        return "null"
    key_lower = key.lower()
    if any(s in key_lower for s in _SENSITIVE_KEYS):
        if isinstance(value, str) and value:
            return f"***{value[-2:]}" if len(value) > 2 else "***"
        return "***"
    return str(value)[:512]


async def log_config_change(
    db: AsyncSession,
    *,
    user_id: str | None,
    command: str,
    key: str | None = None,
    before: str | None = None,
    after: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Append a config change record. Fire-and-forget — failures are logged, not raised."""
    try:
        redacted_key = key or ""
        redacted_before = _redact(redacted_key, before) if before is not None else None
        redacted_after = _redact(redacted_key, after) if after is not None else None

        entry = ConfigAuditLog(
            user_id=user_id,
            command=command,
            key=key,
            before_value=redacted_before,
            after_value=redacted_after,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(entry)
        await db.flush()
    except Exception:
        import logging
        logging.getLogger("bastion.config_audit").exception("config_audit_log write failed")


async def list_config_changes(
    db: AsyncSession,
    *,
    limit: int = 100,
    offset: int = 0,
    command_prefix: str | None = None,
) -> list[dict]:
    """Return recent config change records, newest first."""
    from sqlalchemy import select as _select
    q = _select(ConfigAuditLog).order_by(ConfigAuditLog.created_at.desc()).limit(limit).offset(offset)
    if command_prefix:
        q = q.where(ConfigAuditLog.command.like(f"{escape_like(command_prefix)}%", escape=LIKE_ESCAPE))
    result = await db.execute(q)
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "command": r.command,
            "key": r.key,
            "before_value": r.before_value,
            "after_value": r.after_value,
            "ip_address": r.ip_address,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in result.scalars().all()
    ]


async def compute_audit_integrity_hash(prev_hash: str, row_id: str, command: str, result: str, created_at: str) -> str:
    """Compute a sha256 hash chaining this row to the previous one (SOC 2 CC7)."""
    data = f"{prev_hash}|{row_id}|{command}|{result}|{created_at}"
    return hashlib.sha256(data.encode()).hexdigest()
