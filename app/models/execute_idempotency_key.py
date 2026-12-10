"""DB-backed Idempotency-Key replay store for POST /execute.

A retried mutating command replays the stored response cross-worker instead of
re-dispatching the handler. The UNIQUE constraint on
(idempotency_key, scope, command) is the atomic claim: a concurrent retry that
lands on another worker loses the race and is treated as a duplicate.
"""

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class ExecuteIdempotencyKey(Base):
    __tablename__ = "execute_idempotency_keys"
    __table_args__ = (
        UniqueConstraint(
            "idempotency_key", "scope", "command",
            name="uq_execute_idempotency_key_scope_command",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    scope: Mapped[str] = mapped_column(String(255), nullable=False)
    command: Mapped[str] = mapped_column(String(128), nullable=False)
    response_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
