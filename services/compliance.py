"""Compliance tooling for DPA, SIEM streams, and framework readiness."""

from datetime import datetime, timezone
import hashlib
import hmac
import json
import logging

import httpx
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.audit import AuditLog
from models.compliance import (
    AuditStreamTarget,
    ComplianceStatus,
    DataProcessingAgreement,
    DataProcessingAgreementAcceptance,
)
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.compliance")


DEFAULT_CONTROLS = {
    "SOC2": {
        "immutable_audit_logs": True,
        "siem_streaming": True,
        "consent_management": True,
        "operator_responsibility": "external certification still requires independent audit",
    },
    "HIPAA": {
        "audit_controls": True,
        "data_export_delete": True,
        "operator_responsibility": "deployment, BAA, and safeguards remain operator-managed",
    },
}


async def list_audit_stream_targets(db: AsyncSession) -> list[dict]:
    rows = (await db.execute(select(AuditStreamTarget).order_by(AuditStreamTarget.name))).scalars().all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "sink_type": row.sink_type,
            "target_url": row.target_url,
            "event_types": row.event_types or [],
            "active": row.active,
            "timeout_ms": row.timeout_ms,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in rows
    ]


async def create_audit_stream_target(
    db: AsyncSession,
    *,
    name: str,
    sink_type: str = "http",
    target_url: str | None = None,
    secret: str | None = None,
    event_types: list[str] | None = None,
    active: bool = True,
    timeout_ms: int = 5000,
) -> dict:
    if sink_type not in {"http", "stdout"}:
        raise ValidationError("sink_type must be 'http' or 'stdout'")
    if sink_type == "http" and not target_url:
        raise ValidationError("target_url is required for http sinks")
    existing = await db.execute(select(AuditStreamTarget).where(AuditStreamTarget.name == name))
    row = existing.scalar_one_or_none()
    if row:
        row.sink_type = sink_type
        row.target_url = target_url
        row.secret = secret
        row.event_types = event_types or []
        row.active = active
        row.timeout_ms = timeout_ms
    else:
        row = AuditStreamTarget(
            name=name,
            sink_type=sink_type,
            target_url=target_url,
            secret=secret,
            event_types=event_types or [],
            active=active,
            timeout_ms=timeout_ms,
        )
        db.add(row)
    await db.flush()
    return {"id": row.id, "name": row.name, "sink_type": row.sink_type, "active": row.active}


async def delete_audit_stream_target(db: AsyncSession, name: str) -> dict:
    row = (await db.execute(select(AuditStreamTarget).where(AuditStreamTarget.name == name))).scalar_one_or_none()
    if not row:
        raise NotFoundError("AuditStreamTarget", name)
    await db.delete(row)
    await db.flush()
    return {"deleted": True, "name": name}


async def test_audit_stream_target(db: AsyncSession, name: str) -> dict:
    row = (await db.execute(select(AuditStreamTarget).where(AuditStreamTarget.name == name))).scalar_one_or_none()
    if not row:
        raise NotFoundError("AuditStreamTarget", name)
    payload = {
        "type": "audit.test",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "name": row.name,
        "source": "bastionary",
    }
    result = await _send_stream_payload(row, payload)
    return {"tested": True, "name": row.name, **result}


async def stream_audit_entry(db: AsyncSession, entry: AuditLog) -> None:
    rows = (
        await db.execute(
            select(AuditStreamTarget).where(AuditStreamTarget.active == True)
        )
    ).scalars().all()
    payload = {
        "type": "audit.log",
        "id": entry.id,
        "command": entry.command,
        "result": entry.result,
        "user_id": entry.user_id,
        "team_id": entry.team_id,
        "params": entry.params,
        "error_message": entry.error_message,
        "ip_address": entry.ip_address,
        "user_agent": entry.user_agent,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
        "integrity_hash": entry.integrity_hash,
    }
    for row in rows:
        if row.event_types and "audit.log" not in row.event_types:
            continue
        try:
            await _send_stream_payload(row, payload)
        except Exception:
            logger.exception("audit_stream_failed target=%s", row.name)


async def _send_stream_payload(row: AuditStreamTarget, payload: dict) -> dict:
    if row.sink_type == "stdout":
        logger.info("audit_stream target=%s payload=%s", row.name, json.dumps(payload, default=str))
        return {"delivered": True, "sink_type": row.sink_type}

    body = json.dumps(payload, default=str).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "Bastionary-SIEM/1.0"}
    if row.secret:
        digest = hmac.new(row.secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        headers["X-Bastion-Signature"] = f"sha256={digest}"

    # Refuses internal, loopback, link-local and metadata targets, pins the
    # connection to the validated address and never follows a redirect.
    from utils.ssrf import pinned_async_client
    async with pinned_async_client(
        row.target_url, timeout=max(row.timeout_ms, 500) / 1000.0, follow_redirects=False
    ) as client:
        resp = await client.post(row.target_url, content=body, headers=headers)
        return {"delivered": 200 <= resp.status_code < 300, "status_code": resp.status_code}


async def list_dpas(db: AsyncSession) -> list[dict]:
    rows = (
        await db.execute(
            select(DataProcessingAgreement).order_by(desc(DataProcessingAgreement.created_at))
        )
    ).scalars().all()
    return [_serialize_dpa(row) for row in rows]


async def list_dpa(db: AsyncSession) -> list[dict]:
    return await list_dpas(db)


async def create_dpa(
    db: AsyncSession,
    *,
    version: str,
    title: str,
    content: str,
    created_by: str | None = None,
    subprocessor_summary: dict | None = None,
    active: bool = True,
) -> dict:
    existing = await db.execute(select(DataProcessingAgreement).where(DataProcessingAgreement.version == version))
    row = existing.scalar_one_or_none()
    if row:
        row.title = title
        row.content = content
        row.subprocessor_summary = subprocessor_summary
        row.active = active
        row.created_by = created_by
    else:
        row = DataProcessingAgreement(
            version=version,
            title=title,
            content=content,
            created_by=created_by,
            subprocessor_summary=subprocessor_summary,
            active=active,
        )
        db.add(row)
    await db.flush()
    return _serialize_dpa(row)


async def accept_dpa(
    db: AsyncSession,
    *,
    version: str,
    accepted_by_user_id: str,
    team_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict:
    dpa = (
        await db.execute(
            select(DataProcessingAgreement).where(
                DataProcessingAgreement.version == version,
                DataProcessingAgreement.active == True,
            )
        )
    ).scalar_one_or_none()
    if not dpa:
        raise NotFoundError("DataProcessingAgreement", version)

    acceptance = DataProcessingAgreementAcceptance(
        dpa_id=dpa.id,
        accepted_by_user_id=accepted_by_user_id,
        team_id=team_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(acceptance)
    await db.flush()
    return {
        "accepted": True,
        "version": version,
        "team_id": team_id,
        "accepted_at": acceptance.accepted_at.isoformat() if acceptance.accepted_at else None,
    }


async def list_dpa_acceptances(
    db: AsyncSession, *, team_id: str | None = None, user_id: str | None = None
) -> list[dict]:
    stmt = select(DataProcessingAgreementAcceptance).order_by(desc(DataProcessingAgreementAcceptance.accepted_at))
    if team_id:
        stmt = stmt.where(DataProcessingAgreementAcceptance.team_id == team_id)
    if user_id:
        stmt = stmt.where(DataProcessingAgreementAcceptance.accepted_by_user_id == user_id)
    rows = (await db.execute(stmt)).scalars().all()
    dpa_map = {
        row.id: row
        for row in (
            await db.execute(select(DataProcessingAgreement))
        ).scalars().all()
    }
    return [
        {
            "id": row.id,
            "dpa_id": row.dpa_id,
            "version": dpa_map.get(row.dpa_id).version if dpa_map.get(row.dpa_id) else None,
            "accepted_by_user_id": row.accepted_by_user_id,
            "team_id": row.team_id,
            "accepted_at": row.accepted_at.isoformat() if row.accepted_at else None,
            "ip_address": row.ip_address,
        }
        for row in rows
    ]


def _serialize_dpa(row: DataProcessingAgreement) -> dict:
    return {
        "id": row.id,
        "version": row.version,
        "title": row.title,
        "content": row.content,
        "subprocessor_summary": row.subprocessor_summary,
        "active": row.active,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


async def get_compliance_status(db: AsyncSession) -> dict:
    frameworks = {}
    rows = (await db.execute(select(ComplianceStatus))).scalars().all()
    by_framework = {row.framework.upper(): row for row in rows}
    for framework in ("SOC2", "HIPAA"):
        row = by_framework.get(framework)
        frameworks[framework] = {
            "framework": framework,
            "status": row.status if row else "not_certified",
            "operator_acknowledged": row.operator_acknowledged if row else False,
            "notes": row.notes if row else None,
            "controls": row.controls if row and row.controls is not None else DEFAULT_CONTROLS.get(framework, {}),
        }
    return {"frameworks": frameworks}


async def set_compliance_status(
    db: AsyncSession,
    *,
    framework: str,
    status: str,
    operator_acknowledged: bool = False,
    notes: str | None = None,
    updated_by: str | None = None,
) -> dict:
    framework = framework.upper()
    if framework not in {"SOC2", "HIPAA"}:
        raise ValidationError("framework must be SOC2 or HIPAA")
    if status not in {"not_certified", "readiness", "compliant"}:
        raise ValidationError("status must be not_certified, readiness, or compliant")

    row = (await db.execute(select(ComplianceStatus).where(ComplianceStatus.framework == framework))).scalar_one_or_none()
    if row:
        row.status = status
        row.operator_acknowledged = operator_acknowledged
        row.notes = notes
        row.controls = DEFAULT_CONTROLS.get(framework, {})
        row.updated_by = updated_by
    else:
        row = ComplianceStatus(
            framework=framework,
            status=status,
            operator_acknowledged=operator_acknowledged,
            notes=notes,
            controls=DEFAULT_CONTROLS.get(framework, {}),
            updated_by=updated_by,
        )
        db.add(row)
    await db.flush()
    return {
        "framework": framework,
        "status": row.status,
        "operator_acknowledged": row.operator_acknowledged,
        "notes": row.notes,
        "controls": row.controls,
    }
