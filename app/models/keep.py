"""Keep storage, sync, cursor, and search document models."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class KeepObject(Base):
    __tablename__ = "keep_objects"
    __table_args__ = (
        UniqueConstraint("tenant_id", "bucket", "key", name="uq_keep_objects_tenant_bucket_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), index=True)
    bucket: Mapped[str] = mapped_column(String(63))
    key: Mapped[str] = mapped_column(String(512))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(255), default="application/octet-stream")
    sha256: Mapped[str] = mapped_column(String(64))
    storage_path: Mapped[str] = mapped_column(String(128))
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class KeepSyncDelta(Base):
    __tablename__ = "keep_sync_deltas"
    __table_args__ = (
        Index("ix_keep_sync_deltas_tenant_app_id", "tenant_id", "app_name", "id"),
        Index("ix_keep_sync_deltas_entity", "tenant_id", "app_name", "entity_id"),
        UniqueConstraint(
            "tenant_id", "app_name", "client_id", "client_delta_id",
            name="uq_keep_sync_deltas_idem",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String(36))
    app_name: Mapped[str] = mapped_column(String(63))
    entity_id: Mapped[str] = mapped_column(String(255))
    op: Mapped[str] = mapped_column(String(16))
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    payload_bytes: Mapped[int] = mapped_column(Integer, default=0)
    client_id: Mapped[str] = mapped_column(String(128))
    client_delta_id: Mapped[str] = mapped_column(String(128))
    # Naive UTC, like every other timestamp here; parse_client_ts converts to it.
    client_ts: Mapped[datetime] = mapped_column(DateTime)
    server_ts: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    superseded: Mapped[bool] = mapped_column(Boolean, default=False)


class KeepSyncCursor(Base):
    __tablename__ = "keep_sync_cursors"

    tenant_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    app_name: Mapped[str] = mapped_column(String(63), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    cursor: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class KeepSearchDoc(Base):
    __tablename__ = "keep_search_docs"

    tenant_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    app_name: Mapped[str] = mapped_column(String(63), primary_key=True)
    doc_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    body: Mapped[dict] = mapped_column(JSON)
    text: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
