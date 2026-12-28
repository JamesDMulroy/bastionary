"""SQLAlchemy models for the SERVICE registry and orchestration subsystem."""
import uuid
from datetime import datetime

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column


class ServiceRegistration(Base):
    """Registered service entry in the orchestration registry."""
    __tablename__ = "service_registrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    health_endpoint: Mapped[str | None] = mapped_column(String(512), nullable=True)
    start_cmd: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    pinned_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # JSON list of service names this service depends on
    dependencies: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # Runtime state
    current_pid: Mapped[int | None] = mapped_column(Integer, nullable=True)
    health_status: Mapped[str] = mapped_column(String(32), default="unknown")  # running/stopped/error/unknown
    last_health_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # Resource limits — cpu_shares, memory_mb, max_open_files
    resource_limits: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Deployment strategy metadata
    blue_cmd: Mapped[str | None] = mapped_column(Text, nullable=True)
    green_cmd: Mapped[str | None] = mapped_column(Text, nullable=True)
    active_slot: Mapped[str | None] = mapped_column(String(8), nullable=True)  # "blue" | "green"
    canary_weight: Mapped[int] = mapped_column(Integer, default=0)  # 0-100 traffic percentage
    # Service mesh / LB hints
    mesh_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    lb_algorithm: Mapped[str | None] = mapped_column(String(32), nullable=True)  # round-robin|least-conn|ip-hash
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class ServiceConfig(Base):
    """Encrypted key=value config store per service."""
    __tablename__ = "service_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    service_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    key: Mapped[str] = mapped_column(String(256), nullable=False)
    # Value stored encrypted (Fernet)
    encrypted_value: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class ServiceStack(Base):
    """Named stack definition — ordered list of service names."""
    __tablename__ = "service_stacks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    # Ordered JSON list of service names
    services: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


# ── New models added 2026-04-10 ────────────────────────────────────────────────


class ServiceDiscoveryEntry(Base):
    """Service discovery registry — name/host/port lookup table."""
    __tablename__ = "service_discovery"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    host: Mapped[str] = mapped_column(String(256), nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extra_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    healthy: Mapped[bool] = mapped_column(Boolean, default=True)
    registered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class SecretAuditLog(Base):
    """Audit trail for every secret read, write, rotation, or lease operation."""
    __tablename__ = "secret_audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    service_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    key: Mapped[str | None] = mapped_column(String(256), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)  # READ|WRITE|ROTATE|LEASE|EXPIRE
    actor_user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SecretLease(Base):
    """Time-bounded secret lease — key expires after ttl_seconds."""
    __tablename__ = "secret_leases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    service_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    key: Mapped[str] = mapped_column(String(256), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class CertRecord(Base):
    """TLS certificate record (PEM, issuer, expiry)."""
    __tablename__ = "cert_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    domain: Mapped[str] = mapped_column(String(256), unique=True, index=True, nullable=False)
    # Encrypted PEM cert + key
    encrypted_cert_pem: Mapped[str | None] = mapped_column(Text, nullable=True)
    encrypted_key_pem: Mapped[str | None] = mapped_column(Text, nullable=True)
    issuer: Mapped[str | None] = mapped_column(String(256), nullable=True)  # "letsencrypt" | "self-signed"
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class NetworkNamespace(Base):
    """Virtual network namespace descriptor."""
    __tablename__ = "network_namespaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    cidr: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extra_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ServiceBackupRecord(Base):
    """Service state snapshot (config + registration + stacks)."""
    __tablename__ = "service_backup_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(256), index=True, nullable=False)  # user-supplied label
    service_name: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    # Full JSON snapshot
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
