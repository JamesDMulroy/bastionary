import uuid
from datetime import datetime

from database import Base
from sqlalchemy import DDL, JSON, Boolean, DateTime, ForeignKey, String, event, func
from sqlalchemy.orm import Mapped, mapped_column, relationship


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True, index=True)
    command: Mapped[str] = mapped_column(String(64), index=True)
    params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result: Mapped[str] = mapped_column(String(16))  # success, error, denied
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    # SOC 2 CC7: hash chain for tamper-evidence. sha256(prev_hash + id + command + result + created_at)
    integrity_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Ties the entry to one HTTP request (X-Security-Request-ID) and names what it acted on.
    correlation_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    target_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)


# Append-only: an entry cannot change once its integrity_hash is set (the writer
# inserts, then seals the row with its hash in one transaction). Deleting old rows
# stays allowed for the retention and archive jobs; TRUNCATE is refused.
# Keep in step with alembic revision a917fa0a2026.
AUDIT_LOG_SQLITE_TRIGGER = (
    "CREATE TRIGGER audit_log_sealed_no_update BEFORE UPDATE ON audit_log "
    "WHEN OLD.integrity_hash IS NOT NULL "
    "BEGIN SELECT RAISE(ABORT, 'audit log entries are immutable'); END"
)
AUDIT_LOG_PG_FUNCTION = (
    "CREATE OR REPLACE FUNCTION audit_log_reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ "
    "BEGIN IF TG_OP = 'TRUNCATE' THEN RAISE EXCEPTION 'audit log entries are immutable'; END IF; "
    "IF OLD.integrity_hash IS NOT NULL THEN RAISE EXCEPTION 'audit log entries are immutable'; END IF; "
    "RETURN NEW; END; $$"
)
AUDIT_LOG_PG_TRIGGERS = (
    ("CREATE TRIGGER audit_log_sealed_no_update BEFORE UPDATE ON audit_log "
    "FOR EACH ROW EXECUTE FUNCTION audit_log_reject_mutation()"),
    ("CREATE TRIGGER audit_log_no_truncate BEFORE TRUNCATE ON audit_log "
    "FOR EACH STATEMENT EXECUTE FUNCTION audit_log_reject_mutation()"),
)
event.listen(AuditLog.__table__, "after_create", DDL(AUDIT_LOG_SQLITE_TRIGGER).execute_if(dialect="sqlite"))
event.listen(AuditLog.__table__, "after_create", DDL(AUDIT_LOG_PG_FUNCTION).execute_if(dialect="postgresql"))
for _ddl in AUDIT_LOG_PG_TRIGGERS:
    event.listen(AuditLog.__table__, "after_create", DDL(_ddl).execute_if(dialect="postgresql"))


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    team_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("teams.id"), nullable=True)
    key_prefix: Mapped[str] = mapped_column(String(8), index=True)
    key_hash: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(128))
    scopes: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped["User"] = relationship(back_populates="api_keys", foreign_keys=[user_id])
