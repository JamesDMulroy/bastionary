"""AuthFlow — no-code auth/authorization flow definition.

A flow is a DAG of nodes evaluated at a named trigger point (e.g. "login",
"register"). Definitions are stored as JSON so they can be edited in the UI
without touching code or running a migration.
"""

import uuid
from datetime import datetime

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column


class AuthFlow(Base):
    __tablename__ = "auth_flows"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    trigger: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    definition: Mapped[dict] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
