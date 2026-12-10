"""Append-only, hash-chained security audit storage."""
# covers: BAS-033
from sqlalchemy import BigInteger, CheckConstraint, DDL, Integer, JSON, String, Text, event
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class SecurityAuditEntry(Base):
    __tablename__ = "security_audit_log"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    request_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    event_kind: Mapped[str] = mapped_column(Text, index=True, nullable=False)
    event_time_utc: Mapped[str] = mapped_column(Text, nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(String(36), index=True)
    subject_user_id: Mapped[str | None] = mapped_column(String(36), index=True)
    scope_id: Mapped[str] = mapped_column(Text, nullable=False, default="bastionary-auth")
    capability: Mapped[str | None] = mapped_column(Text)
    before_state: Mapped[dict | None] = mapped_column("before", JSON)
    after_state: Mapped[dict | None] = mapped_column("after", JSON)
    reason_code: Mapped[str | None] = mapped_column(Text)
    source_ip: Mapped[str | None] = mapped_column(Text)
    user_agent: Mapped[str | None] = mapped_column(Text)
    http_method: Mapped[str | None] = mapped_column(Text)
    route_template: Mapped[str | None] = mapped_column(Text)
    http_status: Mapped[int | None] = mapped_column(Integer)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    integrity_hash: Mapped[str] = mapped_column(String(64), nullable=False)


class SecurityAuditHead(Base):
    __tablename__ = "security_audit_head"
    __table_args__ = (CheckConstraint("id = 1", name="ck_security_audit_head_singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_id: Mapped[int | None] = mapped_column(BigInteger)
    last_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="GENESIS")


event.listen(SecurityAuditEntry.__table__, "after_create", DDL("CREATE TRIGGER security_audit_no_update BEFORE UPDATE ON security_audit_log BEGIN SELECT RAISE(ABORT, 'security audit entries are immutable'); END").execute_if(dialect="sqlite"))
event.listen(SecurityAuditEntry.__table__, "after_create", DDL("CREATE TRIGGER security_audit_no_delete BEFORE DELETE ON security_audit_log BEGIN SELECT RAISE(ABORT, 'security audit entries are immutable'); END").execute_if(dialect="sqlite"))
event.listen(SecurityAuditEntry.__table__, "after_create", DDL("CREATE FUNCTION security_audit_reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'security audit entries are immutable'; END; $$").execute_if(dialect="postgresql"))
event.listen(SecurityAuditEntry.__table__, "after_create", DDL("CREATE TRIGGER security_audit_no_update_delete BEFORE UPDATE OR DELETE ON security_audit_log FOR EACH ROW EXECUTE FUNCTION security_audit_reject_mutation()").execute_if(dialect="postgresql"))
event.listen(SecurityAuditEntry.__table__, "after_create", DDL("CREATE TRIGGER security_audit_no_truncate BEFORE TRUNCATE ON security_audit_log FOR EACH STATEMENT EXECUTE FUNCTION security_audit_reject_mutation()").execute_if(dialect="postgresql"))
event.listen(SecurityAuditHead.__table__, "after_create", DDL("INSERT INTO security_audit_head (id, last_id, last_hash) VALUES (1, NULL, 'GENESIS') ON CONFLICT (id) DO NOTHING"))
