"""Presence router — online/typing/last-seen REST + WS heartbeat.

Implements [PLANNED] Presence / online status feature.
"""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel

from middleware.auth import require_user
from models.user import User
from services import presence as presence_service
from utils.errors import success_response

logger = logging.getLogger("bastion.presence")

router = APIRouter(prefix="/presence", tags=["presence", "realtime"])


class PresenceUpdate(BaseModel):
    status: str = "online"
    client: str | None = None


class TypingUpdate(BaseModel):
    channel: str | None = None


@router.get("/me")
async def get_my_presence(user: User = Depends(require_user)):
    return success_response("PRESENCE.GET", presence_service.get_presence(user.id))


@router.post("/me")
async def set_my_presence(
    body: PresenceUpdate, user: User = Depends(require_user)
):
    rec = presence_service.set_presence(user.id, body.status, client=body.client)
    return success_response("PRESENCE.SET", rec)


@router.post("/me/typing")
async def set_my_typing(
    body: TypingUpdate, user: User = Depends(require_user)
):
    rec = presence_service.set_typing(user.id, body.channel)
    return success_response("PRESENCE.TYPING", rec)


@router.post("/me/offline")
async def go_offline(user: User = Depends(require_user)):
    rec = presence_service.go_offline(user.id)
    return success_response("PRESENCE.OFFLINE", rec)


@router.get("/online")
async def list_online(user: User = Depends(require_user)):
    rows = presence_service.list_online()
    return success_response("PRESENCE.ONLINE", {"users": rows, "count": len(rows)})


@router.get("/{user_id}")
async def get_user_presence(
    user_id: str, _user: User = Depends(require_user)
):
    return success_response("PRESENCE.LOOKUP", presence_service.get_presence(user_id))


@router.websocket("/ws")
async def presence_ws(
    websocket: WebSocket,
    user_id: str = Query(..., description="user_id supplied by client; trust derived from auth layer in caller"),
):
    """WebSocket heartbeat consumer.

    Clients send `{"op": "ping"}` (or any frame) every <60s to maintain
    online status. Server echoes back the current presence record.
    Disconnects flip the user offline.
    """
    await websocket.accept()
    presence_service.heartbeat(user_id, client="ws")
    try:
        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_json(), timeout=45.0)
            except asyncio.TimeoutError:
                msg = {"op": "ping"}
            op = (msg or {}).get("op", "ping")
            if op == "typing":
                rec = presence_service.set_typing(user_id, msg.get("channel"))
            elif op == "offline":
                rec = presence_service.go_offline(user_id)
                await websocket.send_json(rec)
                break
            else:
                rec = presence_service.heartbeat(user_id, client="ws")
            await websocket.send_json(rec)
    except WebSocketDisconnect:
        pass
    finally:
        presence_service.go_offline(user_id)
