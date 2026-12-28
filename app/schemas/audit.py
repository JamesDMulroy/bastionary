"""Pydantic v2 schemas for AUDIT.* retention / archival / purge commands."""

from typing import Literal

from pydantic import BaseModel, Field


class SetRetentionParams(BaseModel):
    retention_days: int = Field(..., ge=1, le=36500, description="Retention window in days")
    category: str | None = Field(
        default=None,
        description="Optional command category prefix (e.g. 'LICENSE'). Omit for global policy.",
    )
    archive_to: Literal["none", "file", "s3", "r2"] = Field(
        default="none",
        description="Archival destination for rows that fall outside the window",
    )
    archive_target: str | None = Field(
        default=None,
        description="Destination path or bucket URI (when archive_to is not 'none')",
    )


class GetRetentionParams(BaseModel):
    category: str | None = Field(
        default=None,
        description="Return policy for this category. Omit to return all policies.",
    )


class ArchiveAuditParams(BaseModel):
    older_than_days: int | None = Field(
        default=None,
        ge=1,
        description="Archive rows older than this many days. If omitted, uses configured retention.",
    )
    category: str | None = Field(default=None, description="Archive only rows from this category")
    dry_run: bool = Field(default=True, description="Plan only, do not move rows")
    max_rows: int = Field(default=10000, ge=1, le=1000000, description="Row safety cap")


class PurgeAuditParams(BaseModel):
    older_than_days: int | None = Field(
        default=None,
        ge=1,
        description="Purge rows older than this many days. If omitted, uses configured retention.",
    )
    category: str | None = Field(default=None, description="Purge only rows from this category")
    include_archive: bool = Field(default=False, description="Also purge the archive table")
    confirm_token: str = Field(..., description="Superadmin confirmation token (must be non-empty)")
    dry_run: bool = Field(default=True, description="Plan only, do not delete rows")
