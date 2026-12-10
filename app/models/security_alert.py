"""Durable cursor and source grouping state for security alerts."""
# covers: BAS-037
from sqlalchemy import BigInteger, CheckConstraint, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class SecurityAlertCursor(Base):
    # covers: BAS-037
    __tablename__ = "security_alert_cursor"
    __table_args__ = (CheckConstraint("id = 1", name="ck_security_alert_cursor_singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_event_id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), nullable=False)
    last_event_id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), nullable=False)


class SecurityAlertGroup(Base):
    # covers: BAS-037
    __tablename__ = "security_alert_groups"

    group_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_alert_event_time_utc: Mapped[str | None] = mapped_column(Text, nullable=True)
