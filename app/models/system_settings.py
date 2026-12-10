"""SQLAlchemy models for system administration state.

Covers backup metadata, read replica registrations, and audit log retention
policy. These tables back the SYS.* and AUDIT.* admin commands.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, Integer, BigInteger, Text, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class BackupRecord(Base):
    """Metadata for a database backup artifact.

    The actual file lives on disk (or object storage). This row tracks the
    pointer, creator, size, backend type, and timestamp so admins can list,
    restore, and delete via the SYS.* commands.
    """

    __tablename__ = "backup_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    path: Mapped[str] = mapped_column(String(1024))
    backend: Mapped[str] = mapped_column(String(32), default="sqlite")  # sqlite | postgresql
    backup_type: Mapped[str] = mapped_column(String(32), default="file_copy")  # file_copy | pg_dump | export
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ReadReplica(Base):
    """Registered read replica connection.

    Bastionary can fan out SELECT traffic to registered replicas. Rows here
    only store the registration; actual connection pooling lives in the
    database layer and reads these records at startup or via hot-reload.
    """

    __tablename__ = "read_replicas"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    label: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    connection_url: Mapped[str] = mapped_column(String(1024))
    region: Mapped[str | None] = mapped_column(String(64), nullable=True)
    weight: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    health: Mapped[str] = mapped_column(String(32), default="unknown")  # healthy | degraded | down | unknown
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditRetentionPolicy(Base):
    """Audit log retention policy — global or per-category.

    A row with category=NULL is the global default. A row with a specific
    category overrides retention for commands matching that prefix (e.g.
    "LICENSE" or "AUTH"). Archival target can be set per policy.
    """

    __tablename__ = "audit_retention_policies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    category: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True, index=True)
    retention_days: Mapped[int] = mapped_column(Integer, default=365)
    archive_to: Mapped[str] = mapped_column(String(32), default="none")  # none | file | s3 | r2
    archive_target: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    updated_by: Mapped[str | None] = mapped_column(String(36), nullable=True)


class AuditLogArchive(Base):
    """Archived audit log rows — destination table for AUDIT.ARCHIVE.

    Rather than deleting old audit rows outright, AUDIT.ARCHIVE copies them
    here and removes them from the live table. AUDIT.PURGE deletes
    permanently from either table.
    """

    __tablename__ = "audit_log_archive"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    team_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    command: Mapped[str] = mapped_column(String(64), index=True)
    params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result: Mapped[str] = mapped_column(String(16))
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    archived_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
