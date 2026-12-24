"""Presence service — online/typing/last-seen tracking.

Implements [PLANNED] Presence / online status feature.

Backed by an in-process dict store for dev/single-node deploys. Designed so
that the public API (set/get/heartbeat/typing/list) can be swapped to a
Redis-backed implementation without touching callers — the data shape is
dict[user_id, dict] and every write also stamps `updated_at`.
"""

from __future__ import annotations

import time
from typing import Any

# user_id -> {"status": str, "last_seen": float, "typing_in": str|None,
#             "client": str|None, "updated_at": float}
_state: dict[str, dict[str, Any]] = {}

# How long since last heartbeat before a user is considered offline (seconds).
ONLINE_TTL_SECONDS = 60.0


def _now() -> float:
    return time.time()


def _is_online(entry: dict[str, Any], now: float | None = None) -> bool:
    if not entry or entry.get("status") == "offline":
        return False
    now = now if now is not None else _now()
    return (now - entry.get("last_seen", 0.0)) <= ONLINE_TTL_SECONDS


def set_presence(
    user_id: str,
    status: str = "online",
    *,
    client: str | None = None,
) -> dict[str, Any]:
    """Set or refresh a user's presence record."""
    now = _now()
    entry = _state.get(user_id, {})
    entry.update({
        "status": status,
        "last_seen": now,
        "updated_at": now,
        "client": client or entry.get("client"),
        "typing_in": entry.get("typing_in") if _is_online(entry, now) else None,
    })
    _state[user_id] = entry
    return _serialize(user_id, entry, now)


def heartbeat(user_id: str, *, client: str | None = None) -> dict[str, Any]:
    """Mark the user as alive and online (called from WS pings)."""
    return set_presence(user_id, "online", client=client)


def go_offline(user_id: str) -> dict[str, Any]:
    """Mark the user offline (e.g., on logout/disconnect)."""
    now = _now()
    entry = _state.get(user_id, {})
    entry.update({
        "status": "offline",
        "last_seen": entry.get("last_seen", now),
        "updated_at": now,
        "typing_in": None,
    })
    _state[user_id] = entry
    return _serialize(user_id, entry, now)


def set_typing(user_id: str, channel: str | None) -> dict[str, Any]:
    """Toggle the user's `typing_in` channel (None to clear)."""
    now = _now()
    entry = _state.get(user_id) or {}
    entry["typing_in"] = channel
    entry["updated_at"] = now
    entry.setdefault("status", "online")
    entry.setdefault("last_seen", now)
    _state[user_id] = entry
    return _serialize(user_id, entry, now)


def get_presence(user_id: str) -> dict[str, Any]:
    entry = _state.get(user_id)
    if not entry:
        return {
            "user_id": user_id,
            "status": "offline",
            "online": False,
            "last_seen": None,
            "typing_in": None,
        }
    return _serialize(user_id, entry, _now())


def list_online() -> list[dict[str, Any]]:
    """Return all currently-online users."""
    now = _now()
    return [
        _serialize(uid, entry, now)
        for uid, entry in _state.items()
        if _is_online(entry, now)
    ]


def _serialize(user_id: str, entry: dict[str, Any], now: float) -> dict[str, Any]:
    last_seen = entry.get("last_seen")
    online = _is_online(entry, now)
    return {
        "user_id": user_id,
        "status": entry.get("status", "offline") if online else "offline",
        "online": online,
        "last_seen": last_seen,
        "last_seen_ago": (now - last_seen) if last_seen else None,
        "typing_in": entry.get("typing_in") if _is_online(entry, now) else None,
        "client": entry.get("client"),
        "updated_at": entry.get("updated_at"),
    }
