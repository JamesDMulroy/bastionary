"""Single-use password-reset token ledger.

Tracks consumed reset-token `jti`s so a reset link cannot be replayed across
workers/restarts. Defined in the `models` package (not lazily inside
`services.reset_token_store`) so `import models` registers it in
`Base.metadata` and `create_all` builds the table at startup (Audit B5).
"""

from sqlalchemy import DateTime, Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class UsedResetToken(Base):
    __tablename__ = "used_reset_tokens"

    jti: Mapped[str] = mapped_column(String(255), primary_key=True)
    expires_epoch: Mapped[float] = mapped_column(Float, nullable=False)
    used_at = mapped_column(DateTime, server_default=func.now(), nullable=False)
