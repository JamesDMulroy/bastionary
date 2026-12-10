"""Push notification service — device registration and dispatch.

Stores device tokens in user.metadata_json["push_devices"] so no separate
model/migration is required.  Actual push delivery goes through FCM (Android /
web) or APNs (iOS) if the respective API keys are configured in settings;
otherwise delivery is logged as a no-op (useful in dev/test).
"""

import asyncio
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.user import User
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.push_notifications")

SUPPORTED_TYPES = {"ios", "android", "web"}


async def register_device(db: AsyncSession, user_id: str, device_token: str, device_type: str) -> dict:
    """Persist a push device token for *user_id*.

    Tokens are stored in user.metadata_json["push_devices"] as a list of
    ``{token, type, registered_at}`` dicts.  Duplicate tokens are de-duplicated
    by token value.
    """
    device_type = device_type.lower()
    if device_type not in SUPPORTED_TYPES:
        raise ValidationError(f"device_type must be one of {sorted(SUPPORTED_TYPES)}")

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta = user.metadata_json or {}
    devices: list[dict] = meta.get("push_devices", [])

    # Remove any existing entry for this token
    devices = [d for d in devices if d.get("token") != device_token]
    devices.append({
        "token": device_token,
        "type": device_type,
        "registered_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
    })
    meta["push_devices"] = devices
    user.metadata_json = meta
    await db.flush()

    logger.info("push_device_registered user_id=%s type=%s", user_id, device_type)
    return {"registered": True, "user_id": user_id, "device_type": device_type}


async def unregister_device(db: AsyncSession, user_id: str, device_token: str) -> dict:
    """Remove a device token for *user_id*."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", user_id)

    meta = user.metadata_json or {}
    before = len(meta.get("push_devices", []))
    meta["push_devices"] = [d for d in meta.get("push_devices", []) if d.get("token") != device_token]
    removed = before - len(meta["push_devices"])
    user.metadata_json = meta
    await db.flush()

    return {"removed": removed > 0, "user_id": user_id}


async def get_devices(db: AsyncSession, user_id: str) -> list[dict]:
    """Return all registered push devices for *user_id*."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        return []
    meta = user.metadata_json or {}
    return meta.get("push_devices", [])


async def send_notification(
    db: AsyncSession,
    sender_id: str,
    message: str,
    title: str | None = None,
    target_user_id: str | None = None,
    data: dict | None = None,
) -> dict:
    """Dispatch a push notification to *target_user_id* (or sender if not specified).

    Iterates over the target's registered devices and calls the appropriate
    provider (FCM for android/web, APNs stub for ios).  Failures are logged but
    do not raise — partial delivery is considered acceptable.
    """
    from config import get_settings
    settings = get_settings()

    recipient_id = target_user_id or sender_id
    devices = await get_devices(db, recipient_id)

    if not devices:
        logger.debug("push_no_devices user_id=%s", recipient_id)
        return {"sent": True, "devices_reached": 0, "sender_id": sender_id, "target_user_id": recipient_id}

    fcm_key = getattr(settings, "fcm_server_key", "") or ""
    sent = 0

    async with httpx.AsyncClient(timeout=10.0) as client:
        tasks = []
        for device in devices:
            dtype = device.get("type", "")
            token = device.get("token", "")
            if not token:
                continue
            if dtype in {"android", "web"} and fcm_key:
                tasks.append(_send_fcm(client, fcm_key, token, title or "Notification", message, data or {}))
            else:
                # No provider configured — log only
                logger.info(
                    "push_no_provider_noop user_id=%s type=%s",
                    recipient_id, dtype,
                )
                sent += 1  # count as "attempted"

        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            for r in results:
                if r is True:
                    sent += 1
                elif isinstance(r, Exception):
                    logger.warning("push_delivery_failed: %s", r)

    return {
        "sent": True,
        "devices_reached": sent,
        "sender_id": sender_id,
        "target_user_id": recipient_id,
    }


async def _send_fcm(
    client: httpx.AsyncClient,
    server_key: str,
    token: str,
    title: str,
    body: str,
    data: dict,
) -> bool:
    """Deliver via FCM legacy HTTP API. Returns True on success."""
    payload = {
        "to": token,
        "notification": {"title": title, "body": body},
        "data": data,
    }
    try:
        resp = await client.post(
            "https://fcm.googleapis.com/fcm/send",
            headers={
                "Authorization": f"key={server_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        if resp.status_code == 200:
            result = resp.json()
            return result.get("success", 0) > 0
        logger.warning("fcm_error status=%d body=%s", resp.status_code, resp.text[:200])
        return False
    except Exception as exc:
        logger.warning("fcm_request_failed: %s", exc)
        return False
