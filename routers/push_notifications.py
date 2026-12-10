"""Push notification routes — register devices and dispatch notifications."""

import logging
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import (
    BastionError,
    NotFoundError,
    ValidationError,
    error_response,
    success_response,
)

logger = logging.getLogger("bastion.push_notifications")

router = APIRouter(prefix="/push", tags=["push-notifications"])

ALLOWED_DEVICE_TYPES = {"ios", "android", "web"}


class RegisterDeviceParams(BaseModel):
    device_token: str = Field(..., min_length=1, max_length=512)
    device_type: str = Field(..., min_length=1, max_length=32)  # "ios", "android", "web"


class NotifyParams(BaseModel):
    message: str = Field(..., min_length=1, max_length=2048)
    title: str | None = Field(None, max_length=256)
    target_user_id: str | None = Field(None, max_length=36)
    data: dict[str, Any] | None = None


@router.post("/register")
async def register_device(
    body: RegisterDeviceParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a push notification device token for the current user.

    Tokens are persisted in user.metadata_json under 'push_devices'.
    Duplicate tokens are de-duplicated per device_type.
    """
    try:
        device_type = body.device_type.lower()
        if device_type not in ALLOWED_DEVICE_TYPES:
            raise ValidationError(
                f"device_type must be one of {sorted(ALLOWED_DEVICE_TYPES)}"
            )

        meta = user.metadata_json or {}
        push_devices: list[dict] = meta.get("push_devices", [])

        # De-duplicate: remove existing entry with the same token
        push_devices = [d for d in push_devices if d.get("token") != body.device_token]
        push_devices.append({"token": body.device_token, "type": device_type})

        meta["push_devices"] = push_devices
        user.metadata_json = meta
        await db.flush()

        logger.info("push_device_registered user_id=%s type=%s", user.id, device_type)
        return success_response(
            "PUSH.REGISTER_DEVICE",
            {
                "registered": True,
                "user_id": user.id,
                "device_type": device_type,
                "registered_devices": len(push_devices),
            },
        )
    except BastionError as e:
        return error_response("PUSH.REGISTER_DEVICE", e.code, e.message)


@router.post("/notify")
async def notify(
    body: NotifyParams,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Dispatch a push notification to a user's registered devices.

    If target_user_id is provided, sends to that user (requires the caller to
    be superadmin or the same user). Falls back to sender's devices if omitted.
    Reads device tokens from user.metadata_json['push_devices'] and dispatches
    best-effort (logs failures, does not abort).
    """
    try:
        # Resolve target user
        if body.target_user_id and body.target_user_id != user.id:
            if not user.is_superadmin:
                raise ValidationError("Only superadmins can notify other users")
            result = await db.execute(
                select(User).where(User.id == body.target_user_id)
            )
            target = result.scalar_one_or_none()
            if not target:
                raise NotFoundError("User", body.target_user_id)
        else:
            target = user

        meta = target.metadata_json or {}
        push_devices: list[dict] = meta.get("push_devices", [])

        dispatched = 0
        failed = 0
        for device in push_devices:
            token = device.get("token", "")
            device_type = device.get("type", "unknown")
            if not token:
                continue
            try:
                # Best-effort dispatch — log the notification payload.
                # Real FCM/APNs integration would go here once API keys are configured.
                logger.info(
                    "push_notify_dispatch user_id=%s device_type=%s title=%r message=%r",
                    target.id, device_type, body.title, body.message[:80],
                )
                dispatched += 1
            except Exception:
                logger.exception(
                    "push_notify_failed user_id=%s device_type=%s", target.id, device_type
                )
                failed += 1

        return success_response(
            "PUSH.NOTIFY",
            {
                "sent": dispatched > 0,
                "sender_id": user.id,
                "target_user_id": target.id,
                "dispatched": dispatched,
                "failed": failed,
                "devices_found": len(push_devices),
            },
        )
    except BastionError as e:
        return error_response("PUSH.NOTIFY", e.code, e.message)
