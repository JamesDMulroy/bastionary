"""In-process broadcast of session revocations.

When a session is revoked, the services that end it call
``publish_session_revoked``. Live connections that belong to that session
(the Keep realtime sockets) listen here and close at once instead of waiting
for their next request to be refused.

The hub lives in one process. Running several app processes would need a
shared broadcast (for example a database notify channel); only this module
would change.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class RevocationHub:
    """Fan out ``{"type": "revoked", "session_id", "user_id", "at"}`` events."""

    def __init__(self) -> None:
        self._subs: set[asyncio.Queue] = set()
        self._lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1024)
        async with self._lock:
            self._subs.add(q)
        return q

    async def unsubscribe(self, q: asyncio.Queue) -> None:
        async with self._lock:
            self._subs.discard(q)

    async def publish(self, event: dict) -> int:
        """Send ``event`` to every subscriber. Returns how many received it."""
        async with self._lock:
            targets = list(self._subs)
        delivered = 0
        for q in targets:
            try:
                q.put_nowait(event)
                delivered += 1
            except asyncio.QueueFull:
                logger.warning("revocation_hub_subscriber_queue_full dropping event")
        return delivered


revocation_hub = RevocationHub()


async def publish_session_revoked(session_id: str, user_id: str) -> None:
    """Announce a revoked session. Never raises: a broken listener must not
    block the revoke itself."""
    try:
        await revocation_hub.publish({
            "type": "revoked",
            "session_id": str(session_id),
            "user_id": str(user_id),
            "at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        logger.exception("publish_session_revoked_failed")
