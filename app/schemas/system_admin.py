"""Pydantic v2 schemas for SYS.* administration commands."""

from typing import Literal
from pydantic import BaseModel, Field


# ── Email / signing key ───────────────────────────────────────────────────────

class TestEmailParams(BaseModel):
    to: str = Field(..., description="Recipient email address for the test message")
    subject: str = Field(default="Bastionary SMTP test", description="Message subject")
    body: str = Field(
        default="This is a test email from Bastionary. SMTP is working.",
        description="Plain-text or HTML body",
    )


class RotateSigningKeyParams(BaseModel):
    confirm: bool = Field(default=False, description="Must be true to actually rotate")
    reason: str | None = Field(default=None, description="Optional audit note for the rotation")


# ── Database status / migrate / switch ───────────────────────────────────────

class DbStatusParams(BaseModel):
    include_tables: bool = Field(default=True, description="Return per-table row counts")


class DbMigrateParams(BaseModel):
    target: str = Field(default="head", description="Alembic revision target (default: head)")
    dry_run: bool = Field(default=True, description="If true, plan migrations without running")


class DbSwitchBackendParams(BaseModel):
    backend: Literal["sqlite", "postgresql"] = Field(..., description="Target database backend")
    connection_url: str = Field(..., description="Target connection URL to validate and swap to")
    validate_only: bool = Field(default=True, description="If true, test the connection but do not swap")


# ── Backup / restore ──────────────────────────────────────────────────────────

class BackupCreateParams(BaseModel):
    name: str | None = Field(default=None, description="Backup name (auto-generated if omitted)")
    notes: str | None = Field(default=None, description="Optional notes about this backup")


class BackupRestoreParams(BaseModel):
    name: str = Field(..., description="Name of the backup to restore")
    confirm: bool = Field(default=False, description="Must be true to actually restore")


class BackupListParams(BaseModel):
    limit: int = Field(default=100, ge=1, le=1000)
    backend: str | None = Field(default=None, description="Filter by backend type")


class BackupDeleteParams(BaseModel):
    name: str = Field(..., description="Name of the backup to delete")
    confirm: bool = Field(default=False, description="Must be true to actually delete")


# ── Data portability ──────────────────────────────────────────────────────────

class DbExportParams(BaseModel):
    format: Literal["json", "sql"] = Field(default="json", description="Portable export format")
    tables: list[str] | None = Field(default=None, description="Restrict export to these tables")
    output_path: str | None = Field(default=None, description="Override output file path")


class DbImportParams(BaseModel):
    source_path: str = Field(..., description="Path to the portable export file")
    format: Literal["json", "sql"] = Field(default="json")
    merge: bool = Field(default=True, description="Merge rows by PK instead of replacing")
    dry_run: bool = Field(default=True, description="Parse and validate only")


class MigrateBackendParams(BaseModel):
    target_backend: Literal["sqlite", "postgresql"] = Field(..., description="Destination backend")
    target_connection_url: str = Field(..., description="Destination connection URL")
    include_audit: bool = Field(default=False, description="Copy audit log rows as well")
    dry_run: bool = Field(default=True, description="Plan only, do not write")


# ── Read replicas ─────────────────────────────────────────────────────────────

class AddReadReplicaParams(BaseModel):
    label: str = Field(..., description="Human-readable replica label (must be unique)")
    connection_url: str = Field(..., description="SQLAlchemy-compatible connection URL")
    region: str | None = Field(default=None, description="Region label, e.g. 'us-east-1'")
    weight: int = Field(default=1, ge=0, description="Load-balance weight (0 disables)")


class ListReadReplicasParams(BaseModel):
    include_inactive: bool = Field(default=False)


class RemoveReadReplicaParams(BaseModel):
    label: str = Field(..., description="Label of the replica to remove")
