"""FGA decision log and its JSONL / CEF export (merge plan W10).

Every authorization check (REST /authz/v1 check and batch-check, /fga/check,
the FGA.CHECK command) appends one row in the caller's transaction: the
namespace, subject, action, resource, outcome, the rule that matched, who
asked (user id, and the API key id when a key was used) and the latency.
Request context and attributes are never stored. Rows older than the
retention window (BASTION_FGA_DECISION_LOG_DAYS) are pruned from the expiry
sweep and, opportunistically, every PRUNE_EVERY recorded decisions.
Recording is skipped when BASTION_FGA_LOG_DECISIONS is false.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from itertools import count

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from authz_engine.persistence import DecisionLog
from config import get_settings

PRUNE_EVERY = 1000
EXPORT_MAX = 10000
VENDOR, PRODUCT, VERSION = "Bastionary", "Bastionary", "1"
_counter = count(1)


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _cut(value, n: int):
    return None if value is None else str(value)[:n]


async def record(db: AsyncSession, *, namespace: str, subject: str, action: str,
                 resource: str, allowed: bool, matched_by: str | None = None,
                 reason: str | None = None, actor: str | None = None,
                 api_key_id: str | None = None, latency_ms: float | None = None) -> None:
    """Append one decision in the caller's transaction (no commit)."""
    settings = get_settings()
    if not settings.fga_log_decisions:
        return
    db.add(DecisionLog(
        namespace=_cut(namespace, 128) or "default", subject=_cut(subject, 512) or "",
        action=_cut(action, 128) or "", resource=_cut(resource, 512) or "",
        allowed=bool(allowed), matched_by=_cut(matched_by, 256), reason=_cut(reason, 512),
        actor=_cut(actor, 36), api_key_id=_cut(api_key_id, 36),
        latency_ms=round(float(latency_ms), 3) if latency_ms is not None else None))
    if next(_counter) % PRUNE_EVERY == 0:
        await prune(db, days=settings.fga_decision_log_days)


async def prune(db: AsyncSession, *, days: int | None = None) -> int:
    """Drop decisions older than the retention window. The caller commits."""
    days = get_settings().fga_decision_log_days if days is None else days
    result = await db.execute(delete(DecisionLog).where(
        DecisionLog.ts < _now() - timedelta(days=max(1, int(days)))))
    return result.rowcount or 0


def _row(r: DecisionLog) -> dict:
    return {"id": r.id, "timestamp": r.ts.isoformat() if r.ts else None,
            "namespace": r.namespace, "subject": r.subject, "action": r.action,
            "resource": r.resource, "allowed": bool(r.allowed), "matched_by": r.matched_by,
            "reason": r.reason, "actor": r.actor, "api_key_id": r.api_key_id,
            "latency_ms": r.latency_ms}


def _filtered(*, namespace=None, subject=None, resource=None, allowed=None,
              since: datetime | None = None, until: datetime | None = None):
    stmt = select(DecisionLog)
    if namespace is not None:
        stmt = stmt.where(DecisionLog.namespace == namespace)
    if subject is not None:
        stmt = stmt.where(DecisionLog.subject == subject)
    if resource is not None:
        stmt = stmt.where(DecisionLog.resource == resource)
    if allowed is not None:
        stmt = stmt.where(DecisionLog.allowed == bool(allowed))
    if since is not None:
        stmt = stmt.where(DecisionLog.ts >= _naive(since))
    if until is not None:
        stmt = stmt.where(DecisionLog.ts < _naive(until))
    return stmt


def _naive(ts: datetime) -> datetime:
    return ts.astimezone(timezone.utc).replace(tzinfo=None) if ts.tzinfo else ts


async def query(db: AsyncSession, *, before: int | None = None, limit: int = 100,
                **filters) -> dict:
    """Newest first. ``next_before`` pages to older rows, None at the end."""
    stmt = _filtered(**filters)
    if before is not None:
        stmt = stmt.where(DecisionLog.id < int(before))
    rows = (await db.execute(stmt.order_by(DecisionLog.id.desc()).limit(limit))).scalars().all()
    return {"decisions": [_row(r) for r in rows],
            "next_before": rows[-1].id if len(rows) == limit else None}


async def export_rows(db: AsyncSession, *, limit: int = EXPORT_MAX, **filters) -> list[dict]:
    """Oldest first, at most EXPORT_MAX rows."""
    stmt = _filtered(**filters).order_by(DecisionLog.id).limit(min(limit, EXPORT_MAX))
    return [_row(r) for r in (await db.execute(stmt)).scalars().all()]


def to_jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(r, separators=(",", ":"), sort_keys=True) + "\n" for r in rows)


def _cef_header(value) -> str:
    return str(value).replace("\\", "\\\\").replace("|", "\\|")


def _cef_ext(value) -> str:
    return (str(value).replace("\\", "\\\\").replace("=", "\\=")
            .replace("\r", "\\r").replace("\n", "\\n"))


def to_cef(rows: list[dict]) -> str:
    """ArcSight Common Event Format, one event per line."""
    lines = []
    for r in rows:
        allowed = r["allowed"]
        sig = "allow" if allowed else "deny"
        name = "authorization allowed" if allowed else "authorization denied"
        ts = r["timestamp"]
        rt = int(datetime.fromisoformat(ts).replace(tzinfo=timezone.utc).timestamp() * 1000) if ts else ""
        pairs = [("rt", rt), ("cs1Label", "namespace"), ("cs1", r["namespace"]),
                 ("suser", r["subject"]), ("act", r["action"]),
                 ("cs2Label", "resource"), ("cs2", r["resource"]),
                 ("outcome", "success" if allowed else "failure")]
        if r.get("matched_by"):
            pairs += [("cs3Label", "matched_by"), ("cs3", r["matched_by"])]
        if r.get("reason"):
            pairs.append(("reason", r["reason"]))
        if r.get("api_key_id"):
            pairs += [("cs4Label", "api_key_id"), ("cs4", r["api_key_id"])]
        if r.get("actor"):
            pairs.append(("suid", r["actor"]))
        if r.get("latency_ms") is not None:
            pairs += [("cfp1Label", "latency_ms"), ("cfp1", r["latency_ms"])]
        ext = " ".join(f"{k}={_cef_ext(v)}" for k, v in pairs)
        header = "|".join(_cef_header(x) for x in
                          ("CEF:0", VENDOR, PRODUCT, VERSION, sig, name, 3 if allowed else 7))
        lines.append(f"{header}|{ext}\n")
    return "".join(lines)


async def record_tuple_check(db: AsyncSession, fields: dict, allowed: bool, *, actor=None,
                             api_key_id=None, latency_ms=None) -> None:
    """Log a tuple-shaped check (/fga/check, FGA.CHECK)."""
    await record(db, namespace=fields.get("namespace") or "default",
                 subject=f"{fields['subject_type']}:{fields['subject_id']}",
                 action=fields["relation"],
                 resource=f"{fields['object_type']}:{fields['object_id']}",
                 allowed=allowed, matched_by="tuple" if allowed else None,
                 actor=actor, api_key_id=api_key_id, latency_ms=latency_ms)
