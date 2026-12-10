"""Server-Sent Events (SSE) — real-time event streaming.

Implements the [MISSING] "Server-Sent Events (SSE)" feature.
Clients can subscribe to event streams for real-time updates.
"""

import asyncio
import json
import logging
import time
from collections import defaultdict
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from middleware.auth import require_user
from models.user import User

logger = logging.getLogger("bastion.sse")

router = APIRouter(prefix="/sse", tags=["sse", "realtime"])

# In-memory event queues per user_id
_subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)

# Named-channel pub/sub: channel_name -> list of (user_id, queue) tuples.
# Implements [PLANNED] Pub/sub channels feature on top of existing SSE.
_channel_subscribers: dict[str, list[tuple[str, asyncio.Queue]]] = defaultdict(list)


def publish_event(user_id: str, event_type: str, data: dict) -> None:
    """Publish an event to all SSE subscribers for a user.

    Call this from anywhere in the codebase to push real-time updates.
    """
    queues = _subscribers.get(user_id, [])
    msg = {"type": event_type, "data": data, "timestamp": time.time()}
    for q in queues:
        try:
            q.put_nowait(msg)
        except asyncio.QueueFull:
            pass  # Drop events if subscriber is too slow


def publish_broadcast(event_type: str, data: dict) -> None:
    """Publish an event to ALL connected SSE subscribers."""
    msg = {"type": event_type, "data": data, "timestamp": time.time()}
    for queues in _subscribers.values():
        for q in queues:
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:
                pass


def publish_channel(channel: str, event_type: str, data: dict) -> int:
    """Publish an event to all subscribers of a named channel.

    Returns the number of subscribers that received the event.
    """
    msg = {
        "type": event_type,
        "channel": channel,
        "data": data,
        "timestamp": time.time(),
    }
    delivered = 0
    for _user_id, q in _channel_subscribers.get(channel, []):
        try:
            q.put_nowait(msg)
            delivered += 1
        except asyncio.QueueFull:
            pass
    return delivered


def list_channels() -> dict[str, int]:
    """Return mapping of channel name -> subscriber count."""
    return {ch: len(subs) for ch, subs in _channel_subscribers.items() if subs}


async def _event_stream(user_id: str, queue: asyncio.Queue) -> AsyncGenerator[str, None]:
    """Generate SSE event stream for a subscriber."""
    try:
        # Send initial connection event
        yield f"event: connected\ndata: {json.dumps({'user_id': user_id})}\n\n"

        while True:
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield f"event: {msg['type']}\ndata: {json.dumps(msg['data'], default=str)}\n\n"
            except asyncio.TimeoutError:
                # Send keepalive
                yield ": keepalive\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        if queue in _subscribers.get(user_id, []):
            _subscribers[user_id].remove(queue)
        if not _subscribers.get(user_id):
            _subscribers.pop(user_id, None)


@router.get("/stream")
async def sse_stream(
    request: Request,
    user: User = Depends(require_user),
):
    """Subscribe to real-time events via Server-Sent Events.

    Events include: session alerts, webhook deliveries, system notifications.
    Connection stays open; keepalive pings every 30s.
    """
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subscribers[user.id].append(queue)

    logger.info("sse_connected user=%s total_subscribers=%d",
                user.id, sum(len(v) for v in _subscribers.values()))

    return StreamingResponse(
        _event_stream(user.id, queue),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/subscribers")
async def get_subscriber_count(
    user: User = Depends(require_user),
):
    """Get the number of active SSE subscribers (for monitoring)."""
    total = sum(len(v) for v in _subscribers.values())
    my_count = len(_subscribers.get(user.id, []))
    return {
        "ok": True,
        "total_subscribers": total,
        "my_subscribers": my_count,
    }


# ── Named-channel pub/sub (Pub/sub channels feature) ───────────────────────


async def _channel_event_stream(
    channel: str, user_id: str, queue: asyncio.Queue
) -> AsyncGenerator[str, None]:
    """Generate SSE event stream for a named-channel subscriber."""
    try:
        yield f"event: subscribed\ndata: {json.dumps({'channel': channel, 'user_id': user_id})}\n\n"
        while True:
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=30.0)
                payload = {"channel": msg.get("channel", channel), "data": msg["data"]}
                yield f"event: {msg['type']}\ndata: {json.dumps(payload, default=str)}\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
    except asyncio.CancelledError:
        pass
    finally:
        subs = _channel_subscribers.get(channel, [])
        for entry in list(subs):
            if entry[1] is queue:
                subs.remove(entry)
                break
        if not _channel_subscribers.get(channel):
            _channel_subscribers.pop(channel, None)


@router.get("/channels/{channel}/stream")
async def sse_channel_stream(
    channel: str,
    user: User = Depends(require_user),
):
    """Subscribe to a named pub/sub channel via SSE.

    Implements [PLANNED] Pub/sub channels — clients fan-in by channel name
    rather than by user_id, enabling room/topic semantics.
    """
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _channel_subscribers[channel].append((user.id, queue))
    logger.info(
        "sse_channel_subscribed user=%s channel=%s subscribers=%d",
        user.id, channel, len(_channel_subscribers[channel]),
    )
    return StreamingResponse(
        _channel_event_stream(channel, user.id, queue),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/channels/{channel}/publish")
async def sse_channel_publish(
    channel: str,
    payload: dict,
    user: User = Depends(require_user),
):
    """Publish an event to a named channel.

    Body: {"event": "<type>", "data": {...}}
    """
    event_type = payload.get("event", "message")
    data = payload.get("data", {})
    if not isinstance(data, dict):
        data = {"value": data}
    data.setdefault("publisher", user.id)
    delivered = publish_channel(channel, event_type, data)
    return {"ok": True, "channel": channel, "delivered": delivered}


@router.get("/channels")
async def sse_channels_list(
    user: User = Depends(require_user),
):
    """List all active named channels and their subscriber counts."""
    channels = list_channels()
    return {"ok": True, "channels": channels, "count": len(channels)}
