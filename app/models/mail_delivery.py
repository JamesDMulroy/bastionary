"""Durable mail delivery jobs and privacy-safe attempt receipts."""
# covers: BAS-035
from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class MailDeliveryJob(Base):
    """A durable, idempotently enqueued mail delivery request."""

    __tablename__ = "mail_delivery_jobs"
    __table_args__ = (Index("ix_mail_delivery_jobs_status_next_created", "status", "next_attempt_at_utc", "created_at_utc"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    created_at_utc: Mapped[str] = mapped_column(Text, nullable=False)
    next_attempt_at_utc: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)


class MailDeliveryAttempt(Base):
    """Durable intent and outcome evidence, without message PII."""

    __tablename__ = "mail_delivery_attempts"
    __table_args__ = (Index("ix_mail_delivery_attempts_job_started", "job_id", "started_at_utc"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    job_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    started_at_utc: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    payload_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(Text, nullable=True)
