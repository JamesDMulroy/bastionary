"""Durable append and verification for the security audit hash chain."""
# covers: BAS-033
from __future__ import annotations

import contextvars
import copy
import hashlib
import ipaddress
import json
import logging
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

from database import async_session
from models.security_audit import SecurityAuditEntry, SecurityAuditHead
from sqlalchemy import exists, literal, select, text, true
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request
from utils.client_ip import get_client_ip

logger = logging.getLogger(__name__)
current_security_scope: contextvars.ContextVar[dict[str, Any] | None] = contextvars.ContextVar("current_security_scope", default=None)


class AuditPersistenceError(RuntimeError):
    """The audit record could not be committed reliably."""


def _canonical(entry: dict[str, Any]) -> str:
    # covers: BAS-033
    return json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _envelope(**values: Any) -> dict[str, Any]:
    # covers: BAS-033
    return {"event_id": values["event_id"], "request_id": values["request_id"], "event_kind": values["event_kind"],
            "event_time_utc": values["event_time_utc"], "actor_user_id": values["actor_user_id"],
            "subject_user_id": values["subject_user_id"], "scope_id": values["scope_id"], "capability": values["capability"],
            "before": values["before"], "after": values["after"], "reason_code": values["reason_code"],
            "source_ip": values["source_ip"], "user_agent": values["user_agent"], "http_method": values["http_method"],
            "route_template": values["route_template"], "http_status": values["http_status"]}


def _request_metadata(scope: dict[str, Any]) -> dict[str, Any]:
    """Use only selected observations from an actual HTTP scope."""
    # covers: BAS-033
    if scope.get("type") != "http":
        return {}
    request = Request(scope)
    route = getattr(scope.get("route"), "path", None)
    user_agent = request.headers.get("user-agent")
    state = scope.get("state") or {}
    try:
        source_ip = str(ipaddress.ip_address(get_client_ip(request, default=None)))
    except (ValueError, TypeError):
        source_ip = None
    return {
        "request_id": state.get("security_request_id"),
        "actor_user_id": state.get("security_actor_user_id"),
        "source_ip": source_ip,
        "user_agent_fingerprint": ("sha256:" + hashlib.sha256(user_agent.encode("utf-8")).hexdigest()) if user_agent else None,
        "http_method": scope.get("method"),
        "route_template": route,
    }


async def _persist(session: AsyncSession, values: dict[str, Any]) -> SecurityAuditEntry:
    # covers: BAS-033
    await session.execute(text("INSERT INTO security_audit_head (id, last_hash, last_id) SELECT 1, 'GENESIS', NULL WHERE NOT EXISTS (SELECT 1 FROM security_audit_log) ON CONFLICT (id) DO NOTHING"))
    # This no-op update serializes appenders on both PostgreSQL and SQLite.
    await session.execute(text("UPDATE security_audit_head SET last_hash = last_hash WHERE id = 1"))
    head = (await session.execute(select(SecurityAuditHead).where(SecurityAuditHead.id == 1).execution_options(populate_existing=True))).scalar_one_or_none()
    if head is None:
        raise AuditPersistenceError("security audit head missing")
    tail = (await session.execute(select(SecurityAuditEntry).order_by(SecurityAuditEntry.id.desc()).limit(1).execution_options(populate_existing=True))).scalar_one_or_none()
    expected_id = tail.id if tail else None
    expected_hash = tail.integrity_hash if tail else "GENESIS"
    if head.last_id != expected_id or head.last_hash != expected_hash:
        raise AuditPersistenceError("security audit head inconsistent")
    prev_hash = expected_hash
    digest = hashlib.sha256((prev_hash + "|" + _canonical(_envelope(**values))).encode("ascii")).hexdigest()
    row_values = {key: value for key, value in values.items() if key not in {"before", "after"}}
    row = SecurityAuditEntry(**row_values, before_state=values["before"], after_state=values["after"],
                             prev_hash=prev_hash, integrity_hash=digest)
    session.add(row)
    await session.flush()
    head.last_id, head.last_hash = row.id, digest
    await session.flush()
    return row


async def record_event(event_kind: str, *, db: AsyncSession | None = None, actor_user_id: str | None = None,
                       subject_user_id: str | None = None, capability: str | None = None, before: dict | None = None,
                       after: dict | None = None, reason_code: str | None = None, http_status: int | None = None) -> SecurityAuditEntry:
    # covers: BAS-033
    scope = _request_metadata(current_security_scope.get() or {})
    event_id = str(uuid.uuid4())
    request_id = scope.get("request_id") or str(uuid.uuid4())
    route = scope.get("route_template")
    values = {"event_id": event_id, "request_id": request_id, "event_kind": event_kind,
                  "event_time_utc": datetime.now(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z"),
                  "actor_user_id": actor_user_id if actor_user_id is not None else scope.get("actor_user_id"),
                  "subject_user_id": subject_user_id, "scope_id": "bastionary-auth", "capability": capability,
                  "before": copy.deepcopy(before), "after": copy.deepcopy(after), "reason_code": reason_code, "source_ip": scope.get("source_ip"),
                  "user_agent": scope.get("user_agent_fingerprint"), "http_method": scope.get("http_method"),
                  "route_template": route, "http_status": http_status}
    try:
        if db is not None:
            return await _persist(db, values)
        async with async_session() as session:
            try:
                row = await _persist(session, values)
                await session.commit()
                return row
            except Exception:
                await session.rollback()
                raise
    except Exception as exc:
        logger.critical("security audit persistence failed kind=%s request_id=%s", event_kind, request_id)
        if isinstance(exc, AuditPersistenceError):
            raise
        raise AuditPersistenceError("security audit persistence failed") from exc


def event_to_dict(entry: SecurityAuditEntry) -> dict[str, Any]:
    # covers: BAS-033
    return {"id": entry.id, **_envelope(event_id=entry.event_id, request_id=entry.request_id, event_kind=entry.event_kind,
        event_time_utc=entry.event_time_utc, actor_user_id=entry.actor_user_id, subject_user_id=entry.subject_user_id,
        scope_id=entry.scope_id, capability=entry.capability, before=entry.before_state, after=entry.after_state,
        reason_code=entry.reason_code, source_ip=entry.source_ip, user_agent=entry.user_agent,
        http_method=entry.http_method, route_template=entry.route_template, http_status=entry.http_status),
        "prev_hash": entry.prev_hash, "integrity_hash": entry.integrity_hash}


async def iter_events(db: AsyncSession, *, request_id: str | None = None, after_id: int | None = None,
                      subject_user_id: str | None = None) -> AsyncIterator[dict[str, Any]]:
    # covers: BAS-033
    stmt = select(SecurityAuditEntry)
    if request_id is not None: stmt = stmt.where(SecurityAuditEntry.request_id == request_id)
    if after_id is not None: stmt = stmt.where(SecurityAuditEntry.id > after_id)
    if subject_user_id is not None: stmt = stmt.where(SecurityAuditEntry.subject_user_id == subject_user_id)
    result = await db.stream_scalars(stmt.order_by(SecurityAuditEntry.id).execution_options(populate_existing=True))
    async for row in result:
        yield event_to_dict(row)


async def verify_events(db: AsyncSession) -> dict[str, Any]:
    # One statement includes all entries even if the head is missing, plus a
    # sentinel for an empty log. No later head read can race a concurrent append.
    # covers: BAS-033
    head_snapshot = select(
        SecurityAuditHead.id.label("head_present"),
        SecurityAuditHead.last_id, SecurityAuditHead.last_hash,
    ).where(SecurityAuditHead.id == 1).subquery()
    ids = select(SecurityAuditEntry.id.label("entry_id")).union_all(
        select(literal(None).label("entry_id")).where(
            ~exists(select(SecurityAuditEntry.id))
        )
    ).subquery()
    stmt = select(
        SecurityAuditEntry, head_snapshot.c.head_present,
        head_snapshot.c.last_id, head_snapshot.c.last_hash,
    ).select_from(
        ids.outerjoin(SecurityAuditEntry, SecurityAuditEntry.id == ids.c.entry_id)
        .outerjoin(head_snapshot, true())
    ).order_by(SecurityAuditEntry.id).execution_options(populate_existing=True)
    result = await db.stream(stmt)
    count, bad_count, first_broken, prior_id, prior_hash = 0, 0, None, None, "GENESIS"
    observed_id, observed_hash = None, "GENESIS"
    saw_head = False
    head_id, head_hash = None, None
    async for row in result:
        entry, head_present, head_id, head_hash = row
        saw_head = head_present is not None
        if entry is None:
            observed_id, observed_hash = None, "GENESIS"
            continue
        count += 1
        payload = _envelope(event_id=entry.event_id, request_id=entry.request_id, event_kind=entry.event_kind,
            event_time_utc=entry.event_time_utc, actor_user_id=entry.actor_user_id, subject_user_id=entry.subject_user_id,
            scope_id=entry.scope_id, capability=entry.capability, before=entry.before_state, after=entry.after_state,
            reason_code=entry.reason_code, source_ip=entry.source_ip, user_agent=entry.user_agent,
            http_method=entry.http_method, route_template=entry.route_template, http_status=entry.http_status)
        expected = hashlib.sha256((prior_hash + "|" + _canonical(payload)).encode("ascii")).hexdigest()
        if entry.prev_hash != prior_hash or entry.integrity_hash != expected or (prior_id is not None and entry.id <= prior_id):
            bad_count += 1
            if first_broken is None: first_broken = entry.id
        prior_id, prior_hash = entry.id, entry.integrity_hash
        observed_id, observed_hash = entry.id, entry.integrity_hash
    head_ok = saw_head and head_id == observed_id and head_hash == observed_hash
    if not head_ok:
        bad_count += 1
    return {"ok": bad_count == 0, "count": count, "bad_count": bad_count,
            "first_broken_id": first_broken, "head_consistent": head_ok}
