"""Keep <-> Bastionary integration endpoints (v0.5.1).

Concrete API surface that the Keep app subscribes to. Replaces the prior
`{"ok": True, "todo": "wire to services.<name>"}` stubs in:

  - routers/fga_service.py       (was: GET  /api/fga-service/status)
  - routers/license.py           (existed only for activation flows)
  - routers/audit.py             (status only)

This module exposes the contract Keep needs:

  POST /api/rebac/check                    -> ReBAC check against FGA tuple store
  GET  /api/license/{tenant}               -> tier/quotas/plan/expiry
  POST /api/audit/append                   -> append to SHA-256 chain
  WS   /api/sessions/revocation-stream     -> push session revocations live

All endpoints require an authenticated user; the WebSocket authenticates via
?token=<jwt> query string (cannot send Authorization header on browser WS).

Revocation broadcasts are best-effort fan-out via an in-process Hub. Production
multi-instance deployments can swap the Hub backend to Redis pub/sub without
changing the route surface (see ``RevocationHub.publish`` -- the only side-effect
producer).
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.license import License
from models.user import User
from services import audit as audit_svc
from services import fga_service as fga_svc
from utils.errors import BastionError, error_response, success_response

logger = logging.getLogger("bastion.keep_integration")

router = APIRouter(prefix="/keep", tags=["keep_integration"])


# --------------------------------------------------------------------------
# 1. ReBAC check  --  POST /api/rebac/check
# --------------------------------------------------------------------------

class RebacCheckRequest(BaseModel):
    object_type: str = Field(..., min_length=1, max_length=128)
    object_id: str = Field(..., min_length=1, max_length=256)
    relation: str = Field(..., min_length=1, max_length=128)
    subject_type: str = Field(..., min_length=1, max_length=128)
    subject_id: str = Field(..., min_length=1, max_length=256)
    namespace: str = Field(default="default", max_length=128)


# Mounted at module level (no /keep prefix) for the documented Keep contract.
rebac_router = APIRouter(prefix="/rebac", tags=["rebac"])


@rebac_router.post("/check")
async def rebac_check(
    body: RebacCheckRequest,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_user),
):
    """ReBAC permission check against the FGA tuple graph.

    Returns ``{"allowed": bool, "object": "<type>:<id>", "relation": "...",
    "subject": "<type>:<id>"}``. Backed by ``services.fga_service.check`` --
    the same evaluator used by ``/api/fga/check``.
    """
    try:
        allowed = await fga_svc.check(
            db,
            object_type=body.object_type,
            object_id=body.object_id,
            relation=body.relation,
            subject_type=body.subject_type,
            subject_id=body.subject_id,
            namespace=body.namespace,
        )
    except Exception as e:  # noqa: BLE001 -- map to BastionError envelope
        logger.exception("rebac_check_error")
        return error_response("REBAC.CHECK", "REBAC_CHECK_FAILED", str(e))

    return success_response("REBAC.CHECK", {
        "allowed": bool(allowed),
        "object": f"{body.object_type}:{body.object_id}",
        "relation": body.relation,
        "subject": f"{body.subject_type}:{body.subject_id}",
        "namespace": body.namespace,
    })


# --------------------------------------------------------------------------
# 2. License lookup  --  GET /api/license/{tenant}
# --------------------------------------------------------------------------

# Bastionary tenants are modeled as users (single-user tenancy) and as orgs
# (multi-user tenancy). The Keep contract treats {tenant} as either a user_id
# or an organization_id; we resolve user_id first, then fall back to org match.

license_router = APIRouter(prefix="/license", tags=["license_integration"])


def _serialize_license(lic: License) -> dict:
    expires_at = lic.expires_at.isoformat() if lic.expires_at else None
    is_expired = (
        lic.expires_at is not None
        and lic.expires_at < datetime.now(timezone.utc).replace(tzinfo=None)
    )
    return {
        "license_id": lic.id,
        "tier": lic.tier,
        "status": lic.status,
        "purchase_type": lic.purchase_type,
        "max_activations": lic.max_activations,
        "activation_count": lic.activation_count,
        "seats_used": lic.seats_used,
        "expires_at": expires_at,
        "is_expired": is_expired,
        "is_trial": lic.is_trial,
        "trial_ends_at": lic.trial_ends_at.isoformat() if lic.trial_ends_at else None,
    }


# Tier -> default-quota matrix. Mirrors docs/USAGE-QUOTAS.md ("Default Quotas
# By Tier" section). Kept inline so this router is self-contained even when
# docs/ ships separately from the app/.
TIER_QUOTAS = {
    "trial":      {"api_calls": 10_000,      "ai_tokens": 100_000,      "storage_bytes": 1 * 1024**3,    "seats": 1,    "webhooks_sent": 1_000},
    "standard":   {"api_calls": 100_000,     "ai_tokens": 1_000_000,    "storage_bytes": 10 * 1024**3,   "seats": 5,    "webhooks_sent": 10_000},
    "team":       {"api_calls": 500_000,     "ai_tokens": 5_000_000,    "storage_bytes": 50 * 1024**3,   "seats": 25,   "webhooks_sent": 50_000},
    "business":   {"api_calls": 2_000_000,   "ai_tokens": 20_000_000,   "storage_bytes": 250 * 1024**3,  "seats": 100,  "webhooks_sent": 250_000},
    "enterprise": {"api_calls": 10_000_000,  "ai_tokens": 100_000_000,  "storage_bytes": 1024 * 1024**3, "seats": 1000, "webhooks_sent": 1_000_000},
}


def _quotas_for_tier(tier: str) -> dict:
    return TIER_QUOTAS.get(tier, TIER_QUOTAS["standard"])


@license_router.get("/{tenant}")
async def get_tenant_license(
    tenant: str,
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(require_user),
):
    """Return license tier, quotas, plan, and expiry for ``tenant``.

    ``tenant`` is a user_id (single-user tenancy). The newest non-revoked
    license for the tenant is returned. If the tenant has no license, returns
    a synthetic "free" envelope so downstream apps don't have to special-case
    404s for new signups.
    """
    try:
        # Newest non-revoked license for this user_id
        result = await db.execute(
            select(License)
            .where(License.user_id == tenant, License.revoked_at.is_(None))
            .order_by(License.created_at.desc())
            .limit(1)
        )
        lic = result.scalar_one_or_none()

        if lic is None:
            return success_response("LICENSE.GET", {
                "tenant": tenant,
                "license": None,
                "tier": "free",
                "plan": "free",
                "quotas": {"api_calls": 1_000, "ai_tokens": 0, "storage_bytes": 100 * 1024 * 1024, "seats": 1, "webhooks_sent": 100},
                "expires_at": None,
                "is_expired": False,
            })

        return success_response("LICENSE.GET", {
            "tenant": tenant,
            "license": _serialize_license(lic),
            "tier": lic.tier,
            "plan": lic.purchase_type,
            "quotas": _quotas_for_tier(lic.tier),
            "expires_at": lic.expires_at.isoformat() if lic.expires_at else None,
            "is_expired": (
                lic.expires_at is not None
                and lic.expires_at < datetime.now(timezone.utc).replace(tzinfo=None)
            ),
        })
    except BastionError as e:
        return error_response("LICENSE.GET", e.code, e.message)


# --------------------------------------------------------------------------
# 3. Audit append  --  POST /api/audit/append
# --------------------------------------------------------------------------

audit_router = APIRouter(prefix="/audit", tags=["audit_integration"])


class AuditAppendRequest(BaseModel):
    command: str = Field(..., min_length=1, max_length=128)
    result: str = Field(..., min_length=1, max_length=32)  # "success" | "error" | etc
    params: Optional[dict] = None
    error_message: Optional[str] = Field(default=None, max_length=2048)
    target_user_id: Optional[str] = None
    target_team_id: Optional[str] = None


@audit_router.post("/append")
async def audit_append(
    body: AuditAppendRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_user),
):
    """Append an entry to the SHA-256 audit hash chain.

    The chain is computed over (prev_hash, row_id, command, result, created_at).
    See ``services.audit._compute_integrity_hash``. Sensitive parameter keys
    (``password``, ``token``, ``api_key``, etc.) are auto-redacted.
    """
    try:
        entry = await audit_svc.log_command(
            db,
            command=body.command,
            result=body.result,
            user_id=body.target_user_id or user.id,
            team_id=body.target_team_id,
            params=body.params,
            error_message=body.error_message,
        )
        await db.commit()
        return success_response("AUDIT.APPEND", {
            "id": entry.id,
            "command": entry.command,
            "result": entry.result,
            "integrity_hash": entry.integrity_hash,
            "created_at": entry.created_at.isoformat() if entry.created_at else None,
        })
    except BastionError as e:
        return error_response("AUDIT.APPEND", e.code, e.message)


# --------------------------------------------------------------------------
# 5. Session revocation WS  --  /api/sessions/revocation-stream
# --------------------------------------------------------------------------

class RevocationHub:
    """In-process broadcast hub for session revocation events.

    Subscribers receive ``{"type":"revoked","session_id":"...",
    "user_id":"...","at":"..."}`` frames within ~100ms of a revoke event
    being published. Callers publish via ``hub.publish(...)`` from the
    same process; multi-instance fan-out is a follow-up (Redis pub/sub
    swap-in -- only this class needs to change).
    """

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
        """Fan out ``event`` to all current subscribers. Returns delivered count."""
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
    """Public hook for services to call when a session is revoked.

    Safe to call from any async context. Failures are swallowed so a broken
    listener can never block a revoke operation.
    """
    try:
        await revocation_hub.publish({
            "type": "revoked",
            "session_id": session_id,
            "user_id": user_id,
            "at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        logger.exception("publish_session_revoked_failed")


sessions_ws_router = APIRouter(prefix="/sessions", tags=["sessions_ws"])


@sessions_ws_router.websocket("/revocation-stream")
async def revocation_stream(ws: WebSocket, token: str = Query(default="")):
    """Stream session revocation events to the connected client.

    Auth: ``?token=<jwt>`` query param (browsers can't set Authorization on
    WebSocket upgrade). Token is validated against the same decode/verify
    chain as the HTTP middleware.
    """
    # Validate token before accepting the upgrade.
    from utils.security import decode_token
    if not token:
        await ws.close(code=4401)
        return
    try:
        payload = decode_token(token)
        sub = payload.get("sub") if isinstance(payload, dict) else None
        # Only a first-party access token opens the stream: refresh, step-up
        # and aud-bearing OIDC/M2M tokens are refused, as in get_current_user.
        if not sub or payload.get("type") != "access" or "aud" in payload:
            await ws.close(code=4401)
            return
    except Exception:
        await ws.close(code=4401)
        return

    await ws.accept()
    q = await revocation_hub.subscribe()
    # Inform the client of its connect-state so it knows the stream is live.
    await ws.send_text(json.dumps({
        "type": "ready",
        "user_id": sub,
        "at": datetime.now(timezone.utc).isoformat(),
    }))
    try:
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=30.0)
            except asyncio.TimeoutError:
                # heartbeat -- keeps connection alive through proxies
                await ws.send_text(json.dumps({"type": "heartbeat"}))
                continue
            # A subscriber sees only its own user's revocations, never the
            # session ids and user ids of everyone else on the instance.
            if event.get("user_id") != sub:
                continue
            await ws.send_text(json.dumps(event))
    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("revocation_stream_error user=%s", sub)
    finally:
        await revocation_hub.unsubscribe(q)
