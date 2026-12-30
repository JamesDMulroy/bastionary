"""Keep realtime: tenant-scoped publish and subscribe over one WebSocket.

The token never goes in the URL. The client opens the socket, then sends
``{"action": "auth", "token": "<access token>"}`` as its first frame within
AUTH_TIMEOUT seconds. The token is checked like a bearer token on any other
request, including its session row. The socket closes with code 4001 when
that session is revoked (at once through the revocation hub, and at the
latest at the next periodic session check), when the user is disabled, or
when the token expires. The periodic check, every SESSION_CHECK_SECONDS,
also checks read access again for every subscription: a subscription whose
share was removed ends with an error frame that names its channel.

Frames from the client:
  {"action": "subscribe",   "channel": "c", "tenant": "<optional>"}
  {"action": "unsubscribe", "channel": "c", "tenant": "<optional>"}
  {"action": "publish",     "channel": "c", "tenant": "<optional>", "message": <any JSON>}
Frames to the client:
  {"type": "ready", "user_id"}, {"type": "ok", "action", "channel"},
  {"type": "error", "error", "message"[, "channel", "tenant"]}, {"type": "heartbeat"},
  {"channel", "tenant", "message", "from"}  (a delivered message)

A channel is shared like a bucket, with access object ``channel:<name>``:
subscribe needs read, publish needs write. The owner of a tenant has every
right. A socket that falls behind (more than SEND_QUEUE frames or
MAX_QUEUED_BYTES waiting) is closed instead of stalling the others.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field

import database
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from middleware.auth import (
    _enforce_session_binding,
    _is_impersonation_payload,
    require_user,
    superadmin_needs_mfa,
)
from models.user import User
from services import keep_storage
from services.keep_names import KeepNameError, check_name, check_tenant_id
from services.revocation_hub import revocation_hub
from sqlalchemy import select
from utils.security import decode_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/realtime", tags=["keep"])

AUTH_TIMEOUT = 10.0
HEARTBEAT_SECONDS = 30.0
SESSION_CHECK_SECONDS = 60.0
MAX_MESSAGE_BYTES = 64 * 1024
MAX_FRAME_BYTES = MAX_MESSAGE_BYTES + 4096
MAX_SUBSCRIPTIONS = 100
MAX_SOCKETS_PER_USER = 20
SEND_QUEUE = 256
MAX_QUEUED_BYTES = 1024 * 1024
# Frames a client may send: a burst of FRAME_BURST, refilled at FRAME_RATE a second.
FRAME_RATE = 20
FRAME_BURST = 40

CLOSE_AUTH = 4401
CLOSE_REVOKED = 4001
CLOSE_TOO_MANY = 4429
CLOSE_SLOW = 1013
CLOSE_TOO_BIG = 1009


def session_factory():
    """Database sessions for the socket's checks. Tests replace this."""
    return database.async_session()


@dataclass(eq=False)
class Conn:
    ws: WebSocket
    user_id: str
    session_id: str | None
    queue: asyncio.Queue = field(default_factory=lambda: asyncio.Queue(maxsize=SEND_QUEUE))
    subs: set = field(default_factory=set)
    dropped: bool = False
    queued_bytes: int = 0
    gone: asyncio.Event = field(default_factory=asyncio.Event)
    tokens: float = field(default_factory=lambda: float(FRAME_BURST))
    refilled: float = field(default_factory=time.monotonic)

    def take_frame(self) -> bool:
        """Spend one frame from the rate bucket; False when the client is too fast."""
        now = time.monotonic()
        self.tokens = min(FRAME_BURST, self.tokens + (now - self.refilled) * FRAME_RATE)
        self.refilled = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True

    def offer(self, text: str) -> bool:
        """Queue one frame without waiting. A socket that is full is dropped."""
        if self.dropped:
            return False
        if self.queue.full() or self.queued_bytes + len(text) > MAX_QUEUED_BYTES:
            self.dropped = True
            self.gone.set()
            return False
        self.queue.put_nowait(text)
        self.queued_bytes += len(text)
        return True


class ChannelHub:
    """Who is subscribed to which (tenant, channel), in this process."""

    def __init__(self) -> None:
        self.channels: dict[tuple[str, str], set[Conn]] = {}
        self.sockets: dict[str, int] = {}

    def add(self, conn: Conn, key: tuple[str, str]) -> None:
        self.channels.setdefault(key, set()).add(conn)
        conn.subs.add(key)

    def remove(self, conn: Conn, key: tuple[str, str]) -> None:
        members = self.channels.get(key)
        if members is not None:
            members.discard(conn)
            if not members:
                del self.channels[key]
        conn.subs.discard(key)

    def drop(self, conn: Conn) -> None:
        for key in list(conn.subs):
            self.remove(conn, key)

    def deliver(self, key: tuple[str, str], frame: dict) -> int:
        text = json.dumps(frame)
        delivered = 0
        for conn in list(self.channels.get(key, ())):
            if conn.offer(text):
                delivered += 1
            else:
                self.drop(conn)
        return delivered

    def presence(self, tenant_id: str) -> dict[str, int]:
        return {
            channel: len(members)
            for (tenant, channel), members in sorted(self.channels.items())
            if tenant == tenant_id
        }


hub = ChannelHub()


async def _authenticate(ws: WebSocket, token: object):
    """Return (user, payload) for a valid first-party access token, else None."""
    if not isinstance(token, str) or not token or len(token) > 8192:
        return None
    payload = decode_token(token)
    if not payload or payload.get("type") != "access" or "aud" in payload:
        return None
    # Impersonation sessions do not open realtime sockets.
    if _is_impersonation_payload(payload) or not payload.get("sid"):
        return None
    async with session_factory() as db:
        try:
            await _enforce_session_binding(payload, db, ws)
        except HTTPException:
            return None
        user = (await db.execute(select(User).where(User.id == payload.get("sub")))).scalar_one_or_none()
    if user is None or not user.is_active:
        return None
    # A superadmin without an authenticator app opens no sockets (covers: BS1).
    if superadmin_needs_mfa(user):
        return None
    return user, payload


async def _session_alive(payload: dict, ws: WebSocket) -> bool:
    async with session_factory() as db:
        try:
            await _enforce_session_binding(payload, db, ws)
        except HTTPException:
            return False
        user = (await db.execute(select(User).where(User.id == payload.get("sub")))).scalar_one_or_none()
    return user is not None and bool(user.is_active)


async def _allowed(user_id: str, tenant_id: str, channel: str, relation: str) -> bool:
    async with session_factory() as db:
        return await keep_storage.can_access(
            db, user_id=user_id, tenant_id=tenant_id, bucket=f"channel:{channel}", relation=relation
        )


async def _recheck_subscriptions(conn: Conn) -> None:
    """End every subscription whose read access was removed since it began."""
    if not conn.subs:
        return
    async with session_factory() as db:
        for tenant_id, channel in sorted(conn.subs):
            if await keep_storage.can_access(
                db, user_id=conn.user_id, tenant_id=tenant_id,
                bucket=f"channel:{channel}", relation="read",
            ):
                continue
            hub.remove(conn, (tenant_id, channel))
            _reply(conn, {"type": "error", "error": "FORBIDDEN", "message": "access revoked",
                          "channel": channel, "tenant": tenant_id})


async def _send(ws: WebSocket, frame: dict) -> None:
    await ws.send_text(json.dumps(frame))


def _reply(conn: Conn, frame: dict) -> None:
    """Queue a frame for this socket only. Never waits on a slow client."""
    if not conn.offer(json.dumps(frame)):
        hub.drop(conn)


async def _writer(conn: Conn) -> None:
    while True:
        text = await conn.queue.get()
        conn.queued_bytes -= len(text)
        await conn.ws.send_text(text)


async def _watch_revocation(conn: Conn, q: asyncio.Queue) -> None:
    while True:
        event = await q.get()
        if event.get("session_id") == conn.session_id:
            return


async def _watch_session(conn: Conn, payload: dict, ws: WebSocket) -> None:
    exp = payload.get("exp")
    while True:
        wait = SESSION_CHECK_SECONDS
        if isinstance(exp, (int, float)):
            left = exp - time.time()
            if left <= 0:
                return
            wait = min(wait, left)
        await asyncio.sleep(wait)
        if isinstance(exp, (int, float)) and exp - time.time() <= 0:
            return
        try:
            if not await _session_alive(payload, ws):
                return
            await _recheck_subscriptions(conn)
        except Exception:
            # A database blip must not look like a logout: try again next tick.
            logger.warning("keep realtime session check failed; retrying", exc_info=True)


async def _handle(conn: Conn, frame: dict) -> None:
    action = frame.get("action")
    if action not in ("subscribe", "unsubscribe", "publish"):
        _reply(conn, {"type": "error", "error": "BAD_REQUEST", "message": "unknown action"})
        return
    try:
        channel = check_name(frame.get("channel"), field="channel")
        tenant_id = frame.get("tenant") or conn.user_id
        check_tenant_id(tenant_id)
    except KeepNameError as exc:
        _reply(conn, {"type": "error", "error": "BAD_NAME", "message": str(exc)})
        return
    key = (tenant_id, channel)
    if action == "unsubscribe":
        hub.remove(conn, key)
    elif action == "subscribe":
        if key not in conn.subs and len(conn.subs) >= MAX_SUBSCRIPTIONS:
            _reply(conn, {"type": "error", "error": "TOO_MANY", "message": "too many subscriptions"})
            return
        if not await _allowed(conn.user_id, tenant_id, channel, "read"):
            _reply(conn, {"type": "error", "error": "FORBIDDEN", "message": "access denied"})
            return
        hub.add(conn, key)
    else:
        message = frame.get("message")
        if len(json.dumps(message)) > MAX_MESSAGE_BYTES:
            _reply(conn, {"type": "error", "error": "TOO_LARGE", "message": "message too large"})
            return
        if not await _allowed(conn.user_id, tenant_id, channel, "write"):
            _reply(conn, {"type": "error", "error": "FORBIDDEN", "message": "access denied"})
            return
        hub.deliver(key, {"channel": channel, "tenant": tenant_id, "message": message, "from": conn.user_id})
    _reply(conn, {"type": "ok", "action": action, "channel": channel})


async def _reader(conn: Conn) -> int | None:
    """Read frames until the client leaves. Returns a close code, or None."""
    while True:
        try:
            text = await asyncio.wait_for(conn.ws.receive_text(), timeout=HEARTBEAT_SECONDS)
        except TimeoutError:
            _reply(conn, {"type": "heartbeat"})
            if conn.dropped:
                return CLOSE_SLOW
            continue
        if len(text.encode()) > MAX_FRAME_BYTES:
            return CLOSE_TOO_BIG
        if not conn.take_frame():
            return CLOSE_TOO_MANY
        try:
            frame = json.loads(text)
        except ValueError:
            frame = None
        if not isinstance(frame, dict):
            _reply(conn, {"type": "error", "error": "BAD_REQUEST", "message": "frame must be a JSON object"})
            continue
        await _handle(conn, frame)
        if conn.dropped:
            return CLOSE_SLOW


async def _close(ws: WebSocket, code: int) -> None:
    """Close the socket; a client that already left needs no close frame."""
    try:
        await asyncio.wait_for(ws.close(code=code), 5)
    except Exception:
        logger.debug("ignored error", exc_info=True)


@router.websocket("")
async def realtime(ws: WebSocket):
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_text(), timeout=AUTH_TIMEOUT)
        frame = json.loads(first) if len(first) <= 16384 else None
    except (TimeoutError, ValueError, WebSocketDisconnect):
        frame = None
    auth = None
    if isinstance(frame, dict) and frame.get("action") == "auth":
        auth = await _authenticate(ws, frame.get("token"))
    if auth is None:
        await _close(ws, CLOSE_AUTH)
        return
    user, payload = auth
    user_id = str(user.id)
    if hub.sockets.get(user_id, 0) >= MAX_SOCKETS_PER_USER:
        await _close(ws, CLOSE_TOO_MANY)
        return
    hub.sockets[user_id] = hub.sockets.get(user_id, 0) + 1
    conn = Conn(ws=ws, user_id=user_id, session_id=str(payload.get("sid")))
    revoked_q = await revocation_hub.subscribe()
    tasks: list[asyncio.Task] = []
    close_code = 1000
    try:
        await _send(ws, {"type": "ready", "user_id": user_id})
        reader = asyncio.create_task(_reader(conn))
        writer = asyncio.create_task(_writer(conn))
        revoked = asyncio.create_task(_watch_revocation(conn, revoked_q))
        session = asyncio.create_task(_watch_session(conn, payload, ws))
        gone = asyncio.create_task(conn.gone.wait())
        tasks = [reader, writer, revoked, session, gone]
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        if revoked in done or session in done:
            close_code = CLOSE_REVOKED
        elif gone in done:
            close_code = CLOSE_SLOW
        elif writer in done:
            close_code = 1011
        elif reader in done:
            exc = reader.exception()
            if exc is None and reader.result() is not None:
                close_code = reader.result()
            elif exc is not None and not isinstance(exc, WebSocketDisconnect):
                close_code = 1011
    finally:
        for task in tasks:
            task.cancel()
        for task in tasks:
            try:
                await task
            except BaseException:
                logger.debug("ignored error", exc_info=True)
        hub.drop(conn)
        await revocation_hub.unsubscribe(revoked_q)
        count = hub.sockets.get(user_id, 1) - 1
        if count > 0:
            hub.sockets[user_id] = count
        else:
            hub.sockets.pop(user_id, None)
        await _close(ws, close_code)


@router.get("/presence")
async def presence(user: User = Depends(require_user)):
    """How many sockets listen on each channel of the caller's own tenant."""
    return {"tenant": str(user.id), "channels": hub.presence(str(user.id))}
