from __future__ import annotations

from pydantic import BaseModel, Field


class AuditSearchParams(BaseModel):
    query: str | None = None
    user_id: str | None = None
    team_id: str | None = None
    command: str | None = None
    result: str | None = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=50, ge=1, le=200)


class AuditStatsParams(BaseModel):
    days: int = Field(default=30, ge=1, le=3650)


class DownloadPresignParams(BaseModel):
    license_id: str
    expires_in: int = Field(default=900, ge=60, le=86400)


class MfaRegenerateCodesParams(BaseModel):
    user_id: str | None = None


class UserExportDataParams(BaseModel):
    user_id: str | None = None
    include_audit: bool = True
    include_sessions: bool = True


class InvalidateResetTokensParams(BaseModel):
    user_id: str
    jti: str | None = None
