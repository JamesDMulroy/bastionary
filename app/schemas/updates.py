"""Schemas for the auto-update check endpoint."""
from pydantic import BaseModel
from datetime import datetime


class UpdateCheckParams(BaseModel):
    """Query parameters for checking updates."""
    app_identifier: str  # e.g. "com.summitflux.fluxsheets"
    current_version: str  # e.g. "0.1.0"
    platform: str = "windows"  # windows, macos, linux, android


class AppVersionOut(BaseModel):
    """Response schema for version info."""
    id: str
    app_id: str
    version: str
    platform: str
    download_url: str
    changelog: str | None = None
    release_notes: str | None = None
    file_size: int | None = None
    sha256: str | None = None
    is_prerelease: bool = False
    rollout_percentage: int = 100
    is_rolled_back: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class UpdateCheckResponse(BaseModel):
    """Response for update check: whether an update is available."""
    update_available: bool
    current_version: str
    latest_version: str | None = None
    download_url: str | None = None
    changelog: str | None = None
    release_notes: str | None = None
    file_size: int | None = None
    sha256: str | None = None
    is_prerelease: bool = False


class PublishVersionParams(BaseModel):
    """Parameters for publishing a new app version."""
    app_id: str
    version: str
    platform: str = "windows"
    download_url: str = ""
    changelog: str | None = None
    release_notes: str | None = None
    file_size: int | None = None
    sha256: str | None = None
    is_prerelease: bool = False
    rollout_percentage: int = 100
