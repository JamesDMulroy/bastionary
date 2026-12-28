"""App version tracking model for auto-update checks."""
import uuid
from datetime import datetime

from database import Base
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column


class AppVersion(Base):
    """Stores version info for each app, used by Tauri auto-update checks."""
    __tablename__ = "app_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    app_id: Mapped[str] = mapped_column(String(36), ForeignKey("apps.id"), index=True)
    version: Mapped[str] = mapped_column(String(32))  # semver, e.g. "1.2.3"
    platform: Mapped[str] = mapped_column(String(32), default="windows")  # windows, macos, linux, android
    download_url: Mapped[str] = mapped_column(String(1024), default="")
    changelog: Mapped[str | None] = mapped_column(Text, nullable=True)
    release_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)  # bytes
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_prerelease: Mapped[bool] = mapped_column(default=False)
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=100)  # 0-100, staged rollout
    is_rolled_back: Mapped[bool] = mapped_column(default=False)  # True = version withdrawn
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
