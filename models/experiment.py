"""Persistent A/B experiment models."""

import uuid
from datetime import datetime

from sqlalchemy import String, Integer, DateTime, JSON, Float, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class ExperimentModel(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    flag_code: Mapped[str] = mapped_column(String(128), index=True)
    variants: Mapped[list] = mapped_column(JSON, default=list)
    traffic_percentage: Mapped[int] = mapped_column(Integer, default=100)
    allocation_mode: Mapped[str] = mapped_column(String(32), default="fixed")  # fixed | bandit
    significance_level: Mapped[float] = mapped_column(Float, default=0.05)
    start_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class ExperimentAssignment(Base):
    __tablename__ = "experiment_assignments"
    __table_args__ = (
        UniqueConstraint("experiment_name", "user_id", name="uq_experiment_assignment"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    experiment_name: Mapped[str] = mapped_column(String(128), index=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    variant_name: Mapped[str] = mapped_column(String(128), index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class ExperimentEvent(Base):
    __tablename__ = "experiment_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    experiment_name: Mapped[str] = mapped_column(String(128), index=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    variant_name: Mapped[str] = mapped_column(String(128), index=True)
    event_name: Mapped[str] = mapped_column(String(128), index=True)
    value: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
