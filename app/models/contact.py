"""ContactMessage model — persisted contact-form inquiries.

Moved out of routers/contact.py so the table definition lives in the models
layer with every other ORM model. The __tablename__ and columns are kept
byte-for-byte identical so Base.metadata is unchanged and no migration is
required.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Text, Column

from database import Base


class ContactMessageDB(Base):
    __tablename__ = "contact_messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(128), nullable=False)
    email = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=True)
    message = Column(Text, nullable=False)
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )
    read_at = Column(DateTime, nullable=True)
