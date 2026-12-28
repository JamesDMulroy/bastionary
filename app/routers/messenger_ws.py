from __future__ import annotations

import asyncio
import json
import logging
import secrets
from dataclasses import dataclass

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from config import get_settings

logger = logging.getLogger("bastion.messenger")

router = APIRouter()

# Limits for one connection: a frame larger than this, or more frames than this
# in ten seconds, closes the socket.
MAX_FRAME_BYTES = 64 * 1024
MAX_FRAMES_PER_10S = 120
MAX_CLIENTS = 200

@dataclass
class Client:
    id: str
    ws: WebSocket
    public_key_b64: str | None = None

class Hub:
    def __init__(self) -> None:
        self._clients: dict[str, Client] = {}
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> Client:
        await ws.accept()
        client_id = secrets.token_hex(8)
        client = Client(id=client_id, ws=ws)
        async with self._lock:
            self._clients[client_id] = client
        logger.info("messenger: client_connected id=%s total=%d", client_id, len(self._clients))
        # Inform the client of its assigned id
        await self._safe_send(ws, {
            "id": self._uuid(),
            "type": "hello",
            "timestamp": self._now_ms(),
            "contactId": client_id,
            "publicKey": client.public_key_b64 or "",
        })
        return client

    async def disconnect(self, client_id: str) -> None:
        async with self._lock:
            self._clients.pop(client_id, None)
        logger.info("messenger: client_disconnected id=%s total=%d", client_id, len(self._clients))

    async def set_public_key(self, client_id: str, public_key_b64: str) -> None:
        c = self._clients.get(client_id)
        if c:
            c.public_key_b64 = public_key_b64
            # Broadcast this client's presence to others so they can store the key
            await self._broadcast_except(client_id, {
                "id": self._uuid(),
                "type": "hello",
                "timestamp": self._now_ms(),
                "contactId": client_id,
                "publicKey": public_key_b64,
            })

    async def handle_frame(self, sender_id: str, frame: dict) -> None:
        t = str(frame.get("type", ""))
        # Normalize: set contactId to sender for recipients
        frame["contactId"] = sender_id
        frame["id"] = frame.get("id") or self._uuid()
        frame["timestamp"] = frame.get("timestamp") or self._now_ms()
        if t in {"message", "typing", "receipt", "reaction", "file-chunk"}:
            await self._broadcast_except(sender_id, frame)
        elif t == "ping":
            # Respond only to sender with pong
            await self._send_to(sender_id, {"id": self._uuid(), "type": "pong", "timestamp": self._now_ms()})
        elif t == "hello":
            # Client announcing its public key
            pk = str(frame.get("publicKey") or "")
            if pk:
                await self.set_public_key(sender_id, pk)
        else:
            # Ignore unknown types
            pass

    async def _broadcast_except(self, sender_id: str, payload: dict) -> None:
        async with self._lock:
            targets = [c.ws for cid, c in self._clients.items() if cid != sender_id]
        await asyncio.gather(*(self._safe_send(ws, payload) for ws in targets), return_exceptions=True)

    async def _send_to(self, client_id: str, payload: dict) -> None:
        c = self._clients.get(client_id)
        if c:
            await self._safe_send(c.ws, payload)

    @staticmethod
    async def _safe_send(ws: WebSocket, payload: dict) -> None:
        try:
            await ws.send_text(json.dumps(payload))
        except Exception:
            # best-effort
            logger.debug("ignored error", exc_info=True)

    @staticmethod
    def _uuid() -> str:
        # lightweight uuid4-like
        return f"{secrets.token_hex(4)}-{secrets.token_hex(2)}-{secrets.token_hex(2)}-{secrets.token_hex(2)}-{secrets.token_hex(6)}"

    @staticmethod
    def _now_ms() -> int:
        return int(asyncio.get_event_loop().time() * 1000)

hub = Hub()

def _origin_allowed(ws: WebSocket) -> bool:
    """A browser always sends Origin on a WebSocket upgrade; accept only our own
    origins. A non-browser client sends none and is held to the token alone."""
    origin = ws.headers.get("origin")
    if not origin:
        return True
    settings = get_settings()
    allowed = {o.rstrip("/") for o in settings.cors_origins}
    allowed.add(str(getattr(settings, "app_url", "") or "").rstrip("/"))
    return origin.rstrip("/") in allowed


@router.websocket("/ws/messenger")
async def messenger_ws(ws: WebSocket, token: str = Query(default="")):
    """Relay socket. Off unless BASTION_MESSENGER_WS_ENABLED is set, and then
    open only to a caller holding a valid first-party access token
    (``?token=<jwt>``; browsers cannot set Authorization on the upgrade)."""
    from utils.security import decode_token
    if not get_settings().messenger_ws_enabled:
        await ws.close(code=4403)
        return
    payload = decode_token(token) if token else None
    if (not isinstance(payload, dict) or not payload.get("sub")
            or payload.get("type") != "access" or "aud" in payload
            or not _origin_allowed(ws)):
        await ws.close(code=4401)
        return
    if len(hub._clients) >= MAX_CLIENTS:
        await ws.close(code=4429)
        return
    client = await hub.connect(ws)
    loop = asyncio.get_event_loop()
    window_start, frames = loop.time(), 0
    try:
        while True:
            raw = await ws.receive_text()
            if len(raw) > MAX_FRAME_BYTES:
                await ws.close(code=1009)
                break
            now = loop.time()
            if now - window_start > 10.0:
                window_start, frames = now, 0
            frames += 1
            if frames > MAX_FRAMES_PER_10S:
                await ws.close(code=4429)
                break
            try:
                data = json.loads(raw)
            except Exception:
                logger.debug("ignored error", exc_info=True)
                continue
            if not isinstance(data, dict):
                continue
            await hub.handle_frame(client.id, data)
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("messenger_ws_error id=%s", client.id)
    finally:
        await hub.disconnect(client.id)
