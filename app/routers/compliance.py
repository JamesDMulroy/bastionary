"""Compliance routes — DPA management, SIEM streams, framework status."""

from database import get_db
from fastapi import APIRouter, Depends, Request
from middleware.auth import require_superadmin
from models.user import User
from schemas.compliance import (
    AuditStreamCreateParams,
    ComplianceSetStatusParams,
    DpaAcceptParams,
    DpaCreateParams,
)
from services import compliance as svc
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, success_response

router = APIRouter(prefix="/compliance", tags=["compliance"])


@router.get("/status")
async def get_status(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        return success_response("COMPLIANCE.STATUS", await svc.get_compliance_status(db))
    except BastionError as e:
        return error_response("COMPLIANCE.STATUS", e.code, e.message)


@router.put("/status")
async def set_status(
    body: ComplianceSetStatusParams,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        result = await svc.set_compliance_status(
            db,
            framework=body.framework,
            status=body.status,
            operator_acknowledged=body.operator_acknowledged,
            notes=body.notes,
            updated_by=str(admin.id),
        )
        await db.commit()
        return success_response("COMPLIANCE.STATUS.UPDATE", result)
    except BastionError as e:
        return error_response("COMPLIANCE.STATUS.UPDATE", e.code, e.message)


@router.get("/audit-streams")
async def list_audit_streams(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        return success_response("COMPLIANCE.AUDIT_STREAMS.LIST", await svc.list_audit_stream_targets(db))
    except BastionError as e:
        return error_response("COMPLIANCE.AUDIT_STREAMS.LIST", e.code, e.message)


@router.post("/audit-streams")
async def create_audit_stream(
    body: AuditStreamCreateParams,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        result = await svc.create_audit_stream_target(
            db,
            name=body.name,
            sink_type=body.sink_type,
            target_url=body.target_url,
            secret=body.secret,
            event_types=body.event_types,
            active=body.active,
            timeout_ms=body.timeout_ms,
        )
        await db.commit()
        return success_response("COMPLIANCE.AUDIT_STREAMS.UPSERT", result)
    except BastionError as e:
        return error_response("COMPLIANCE.AUDIT_STREAMS.UPSERT", e.code, e.message)


@router.delete("/audit-streams/{name}")
async def delete_audit_stream(
    name: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        result = await svc.delete_audit_stream_target(db, name)
        await db.commit()
        return success_response("COMPLIANCE.AUDIT_STREAMS.DELETE", result)
    except BastionError as e:
        return error_response("COMPLIANCE.AUDIT_STREAMS.DELETE", e.code, e.message)


@router.post("/audit-streams/{name}/test")
async def test_audit_stream(
    name: str,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        return success_response("COMPLIANCE.AUDIT_STREAMS.TEST", await svc.test_audit_stream_target(db, name))
    except BastionError as e:
        return error_response("COMPLIANCE.AUDIT_STREAMS.TEST", e.code, e.message)


@router.get("/dpas")
async def list_dpas(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        return success_response("COMPLIANCE.DPAS.LIST", await svc.list_dpas(db))
    except BastionError as e:
        return error_response("COMPLIANCE.DPAS.LIST", e.code, e.message)


@router.post("/dpas")
async def create_dpa(
    body: DpaCreateParams,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_superadmin),
):
    try:
        result = await svc.create_dpa(
            db,
            version=body.version,
            title=body.title,
            content=body.content,
            created_by=str(admin.id),
            subprocessor_summary=body.subprocessor_summary,
            active=body.active,
        )
        await db.commit()
        return success_response("COMPLIANCE.DPAS.CREATE", result)
    except BastionError as e:
        return error_response("COMPLIANCE.DPAS.CREATE", e.code, e.message)


@router.post("/dpas/accept")
async def accept_dpa(
    body: DpaAcceptParams,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_superadmin),
):
    try:
        result = await svc.accept_dpa(
            db,
            version=body.version,
            accepted_by_user_id=str(user.id),
            team_id=body.team_id,
            ip_address=get_client_ip(request, default=None),
            user_agent=request.headers.get("user-agent"),
        )
        await db.commit()
        return success_response("COMPLIANCE.DPAS.ACCEPT", result)
    except BastionError as e:
        return error_response("COMPLIANCE.DPAS.ACCEPT", e.code, e.message)


@router.get("/dpas/acceptances")
async def list_dpa_acceptances(
    team_id: str | None = None,
    user_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_superadmin),
):
    try:
        return success_response("COMPLIANCE.DPAS.ACCEPTANCES", await svc.list_dpa_acceptances(db, team_id=team_id, user_id=user_id))
    except BastionError as e:
        return error_response("COMPLIANCE.DPAS.ACCEPTANCES", e.code, e.message)
