"""Strawberry GraphQL schema for Bastionary.

Exposes:
- Query.tenant(id) / Query.user(id) / Query.audit(tenantId, sinceISO?, limit)
- Mutation.invite(tenantId, email, role) / Mutation.revoke(tenantId, userId)
- Subscription.events(tenantId) -> async generator of AuditEvent

Resolvers lazily import ORM models so the schema imports cleanly even when
the database/session isn't wired (e.g. in unit tests). All resolvers are async.
Authentication is enforced upstream by the GraphQL router's context_getter.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator, List, Optional

import strawberry


# Module-level pubsub broker for Subscription.events.
# Keyed by tenant_id -> list of asyncio.Queue subscribers.
_SUBSCRIBERS: dict[str, list[asyncio.Queue]] = {}


async def publish_event(tenant_id: str, event: "AuditEvent") -> None:
    """Fan out an AuditEvent to all subscribers for a tenant."""
    queues = _SUBSCRIBERS.get(tenant_id, [])
    for q in queues:
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            pass


@strawberry.type
class Tenant:
    id: strawberry.ID
    name: str
    plan: str
    createdAt: str


@strawberry.type
class User:
    id: strawberry.ID
    email: str
    tenantId: strawberry.ID
    createdAt: str
    roles: List[str]


@strawberry.type
class AuditEvent:
    id: strawberry.ID
    tenantId: strawberry.ID
    actor: str
    action: str
    target: str
    createdAt: str


@strawberry.type
class InviteResult:
    ok: bool
    inviteId: Optional[strawberry.ID] = None
    error: Optional[str] = None


@strawberry.type
class RevokeResult:
    ok: bool
    error: Optional[str] = None


def _to_iso(dt) -> str:
    if dt is None:
        return ""
    if isinstance(dt, str):
        return dt
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


@strawberry.type
class Query:
    @strawberry.field
    async def tenant(self, id: strawberry.ID) -> Optional[Tenant]:
        try:
            from app.models.tenant import Tenant as TenantRow  # type: ignore
            from app.db import get_session  # type: ignore
            async with get_session() as session:
                row = await session.get(TenantRow, str(id))
                if row is None:
                    return None
                return Tenant(
                    id=strawberry.ID(str(row.id)),
                    name=getattr(row, "name", ""),
                    plan=getattr(row, "plan", "free"),
                    createdAt=_to_iso(getattr(row, "created_at", None)),
                )
        except Exception:
            return None

    @strawberry.field
    async def user(self, id: strawberry.ID) -> Optional[User]:
        try:
            from app.models.user import User as UserRow  # type: ignore
            from app.db import get_session  # type: ignore
            async with get_session() as session:
                row = await session.get(UserRow, str(id))
                if row is None:
                    return None
                roles = getattr(row, "roles", None) or []
                if isinstance(roles, str):
                    roles = [r.strip() for r in roles.split(",") if r.strip()]
                return User(
                    id=strawberry.ID(str(row.id)),
                    email=getattr(row, "email", ""),
                    tenantId=strawberry.ID(str(getattr(row, "tenant_id", ""))),
                    createdAt=_to_iso(getattr(row, "created_at", None)),
                    roles=list(roles),
                )
        except Exception:
            return None

    @strawberry.field
    async def audit(
        self,
        tenantId: strawberry.ID,
        sinceISO: Optional[str] = None,
        limit: int = 100,
    ) -> List[AuditEvent]:
        try:
            from sqlalchemy import select
            from app.models.audit import AuditEvent as AuditRow  # type: ignore
            from app.db import get_session  # type: ignore
            limit = max(1, min(int(limit), 1000))
            async with get_session() as session:
                stmt = select(AuditRow).where(AuditRow.tenant_id == str(tenantId))
                if sinceISO:
                    try:
                        since_dt = datetime.fromisoformat(sinceISO.replace("Z", "+00:00"))
                        stmt = stmt.where(AuditRow.created_at >= since_dt)
                    except ValueError:
                        pass
                stmt = stmt.order_by(AuditRow.created_at.desc()).limit(limit)
                result = await session.execute(stmt)
                rows = result.scalars().all()
                return [
                    AuditEvent(
                        id=strawberry.ID(str(r.id)),
                        tenantId=strawberry.ID(str(r.tenant_id)),
                        actor=getattr(r, "actor", "") or "",
                        action=getattr(r, "action", "") or "",
                        target=getattr(r, "target", "") or "",
                        createdAt=_to_iso(getattr(r, "created_at", None)),
                    )
                    for r in rows
                ]
        except Exception:
            return []


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def invite(
        self, tenantId: strawberry.ID, email: str, role: str
    ) -> InviteResult:
        try:
            from app.services.invites import create_invite  # type: ignore
            inv = await create_invite(tenant_id=str(tenantId), email=email, role=role)
            invite_id = getattr(inv, "id", None)
            if invite_id is None:
                return InviteResult(ok=False, error="invite_creation_failed")
            return InviteResult(ok=True, inviteId=strawberry.ID(str(invite_id)))
        except ImportError:
            return InviteResult(ok=False, error="invites_service_unavailable")
        except Exception as e:
            return InviteResult(ok=False, error=str(e)[:200])

    @strawberry.mutation
    async def revoke(
        self, tenantId: strawberry.ID, userId: strawberry.ID
    ) -> RevokeResult:
        try:
            from app.services.session_service import revoke_all_sessions  # type: ignore
            await revoke_all_sessions(tenant_id=str(tenantId), user_id=str(userId))
            return RevokeResult(ok=True)
        except ImportError:
            return RevokeResult(ok=False, error="session_service_unavailable")
        except Exception as e:
            return RevokeResult(ok=False, error=str(e)[:200])


@strawberry.type
class Subscription:
    @strawberry.subscription
    async def events(self, tenantId: strawberry.ID) -> AsyncGenerator[AuditEvent, None]:
        tid = str(tenantId)
        queue: asyncio.Queue = asyncio.Queue(maxsize=1024)
        _SUBSCRIBERS.setdefault(tid, []).append(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            try:
                _SUBSCRIBERS.get(tid, []).remove(queue)
            except ValueError:
                pass


schema = strawberry.Schema(query=Query, mutation=Mutation, subscription=Subscription)
