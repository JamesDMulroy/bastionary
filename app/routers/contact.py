"""Contact form endpoint — saves inquiries to the DB."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_superadmin
from models.contact import ContactMessageDB
from models.user import User
from services.email_service import (
    send_contact_confirmation_email,
    send_contact_notification_email,
)
from utils.errors import BastionError, NotFoundError, error_response, success_response

router = APIRouter(prefix="/contact", tags=["contact"])


class ContactRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    subject: str = Field(default="", max_length=255)
    message: str = Field(..., min_length=10, max_length=4000)


def _msg_dict(m: ContactMessageDB) -> dict:
    return {
        "id": m.id,
        "name": m.name,
        "email": m.email,
        "subject": m.subject,
        "message": m.message,
        "created_at": m.created_at.isoformat() if m.created_at else None,
        "read_at": m.read_at.isoformat() if m.read_at else None,
    }


@router.post("")
@router.post("/send")
async def send_contact(body: ContactRequest, db: AsyncSession = Depends(get_db)):
    """Public endpoint — anyone can submit a contact message."""
    try:
        msg = ContactMessageDB(
            name=body.name,
            email=str(body.email),
            subject=body.subject or None,
            message=body.message,
        )
        db.add(msg)
        await db.flush()
        await send_contact_confirmation_email(str(body.email), body.name)
        await send_contact_notification_email(
            sender_name=body.name,
            sender_email=str(body.email),
            subject=body.subject or "",
            message=body.message,
        )
        return success_response("CONTACT.SEND", {"received": True, "id": msg.id})
    except BastionError as e:
        return error_response("CONTACT.SEND", e.code, e.message)


@router.get("/list")
async def list_messages(
    limit: int = 50,
    offset: int = 0,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: list all contact messages."""
    try:
        result = await db.execute(
            select(ContactMessageDB)
            .order_by(ContactMessageDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        msgs = result.scalars().all()
        return success_response("CONTACT.LIST", {"items": [_msg_dict(m) for m in msgs]})
    except BastionError as e:
        return error_response("CONTACT.LIST", e.code, e.message)


@router.patch("/{message_id}/read")
async def mark_read(
    message_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    """Admin: mark a message as read."""
    try:
        result = await db.execute(
            select(ContactMessageDB).where(ContactMessageDB.id == message_id)
        )
        msg = result.scalar_one_or_none()
        if not msg:
            raise NotFoundError("ContactMessage", message_id)
        msg.read_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await db.flush()
        return success_response("CONTACT.READ", _msg_dict(msg))
    except BastionError as e:
        return error_response("CONTACT.READ", e.code, e.message)
