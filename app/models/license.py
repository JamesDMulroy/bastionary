import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class License(Base):
    __tablename__ = "licenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    app_id: Mapped[str] = mapped_column(String(36), ForeignKey("apps.id"), index=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    key_hash: Mapped[str] = mapped_column(String(64))
    tier: Mapped[str] = mapped_column(String(32), default="standard")
    status: Mapped[str] = mapped_column(String(32), default="active", index=True)
    purchase_type: Mapped[str] = mapped_column(String(32), default="one_time")
    machine_fingerprint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    max_activations: Mapped[int] = mapped_column(Integer, default=3)
    activation_count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    purchased_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Trial tracking
    is_trial: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    trial_started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    trial_extended_count: Mapped[int] = mapped_column(Integer, default=0)

    # Pause/resume
    paused_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    pause_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Seat tracking
    seats_used: Mapped[int] = mapped_column(Integer, default=0)

    grace_ends_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    app: Mapped["App"] = relationship("App", foreign_keys=[app_id])
    downloads: Mapped[list["Download"]] = relationship("Download", back_populates="license", cascade="all, delete-orphan")
