"""Consent management router — GDPR consent CRUD and user consent tracking."""

from database import get_db
from fastapi import APIRouter, Depends, Query, Request
from middleware.auth import require_superadmin, require_user
from models.user import User
from pydantic import BaseModel
from services.compliance import (
    accept_dpa,
    create_dpa,
    get_compliance_status,
    list_dpa,
    list_dpa_acceptances,
    set_compliance_status,
)
from services.consent import (
    create_consent_type,
    delete_consent_type,
    get_consent_history,
    get_user_consents,
    list_consent_types,
    record_consent,
    update_consent_type,
)
from sqlalchemy.ext.asyncio import AsyncSession
from utils.client_ip import get_client_ip
from utils.errors import BastionError, error_response, public_message, success_response

router = APIRouter(prefix="/consent", tags=["consent", "gdpr"])


class CreateConsentTypeRequest(BaseModel):
    code: str
    name: str
    description: str = ""
    required: bool = False


class UpdateConsentTypeRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    required: bool | None = None


class RecordConsentRequest(BaseModel):
    consent_code: str
    granted: bool


class CreateDPARequest(BaseModel):
    version: str
    title: str
    content: str
    subprocessor_summary: dict | None = None
    active: bool = True


class AcceptDPARequest(BaseModel):
    team_id: str | None = None


class ComplianceStatusRequest(BaseModel):
    framework: str
    status: str
    operator_acknowledged: bool = False
    notes: str | None = None


# ── Admin: Consent Type CRUD ─────────────────────────────────────────────────

@router.get("/types")
async def list_types(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    types = await list_consent_types(db)
    return success_response("CONSENT.TYPES.LIST", {"types": types, "count": len(types)})


@router.post("/types")
async def create_type(
    body: CreateConsentTypeRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        ct = await create_consent_type(db, **body.model_dump())
        return success_response("CONSENT.TYPES.CREATE", ct)
    except BastionError as e:
        return error_response("CONSENT.TYPES.CREATE", e.code, e.message)


@router.patch("/types/{code}")
async def update_type(
    code: str,
    body: UpdateConsentTypeRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    ct = await update_consent_type(db, code, **body.model_dump(exclude_none=True))
    if not ct:
        return error_response("CONSENT.TYPES.UPDATE", "NOT_FOUND", f"Consent type '{code}' not found")
    return success_response("CONSENT.TYPES.UPDATE", ct)


@router.delete("/types/{code}")
async def delete_type(
    code: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    deleted = await delete_consent_type(db, code)
    if not deleted:
        return error_response("CONSENT.TYPES.DELETE", "NOT_FOUND", f"Consent type '{code}' not found")
    return success_response("CONSENT.TYPES.DELETE", {"deleted": True})


# ── User: Record and view consents ───────────────────────────────────────────

@router.get("/me")
async def get_my_consents(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all consent decisions for the current user."""
    consents = await get_user_consents(db, user.id)
    return success_response("CONSENT.GET", {"consents": consents})


@router.post("/me")
async def record_my_consent(
    body: RecordConsentRequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Record a consent decision for the current user."""
    try:
        ip = get_client_ip(request, default=None)
        ua = request.headers.get("user-agent", "")
        result = await record_consent(db, user.id, body.consent_code,
                                       body.granted, ip=ip, user_agent=ua)
        return success_response("CONSENT.RECORD", result)
    except ValueError as e:
        return error_response("CONSENT.RECORD", "VALIDATION_ERROR", public_message(e))
    except BastionError as e:
        return error_response("CONSENT.RECORD", e.code, e.message)


@router.get("/me/history")
async def get_my_consent_history(
    consent_code: str | None = Query(None),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get full consent decision history for audit trail."""
    history = await get_consent_history(db, user.id, consent_code=consent_code)
    return success_response("CONSENT.HISTORY", {"history": history})


# ── Admin: View any user's consents ──────────────────────────────────────────

@router.get("/users/{user_id}")
async def admin_get_user_consents(
    user_id: str,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    consents = await get_user_consents(db, user_id)
    return success_response("CONSENT.ADMIN.GET", {"user_id": user_id, "consents": consents})


@router.get("/users/{user_id}/history")
async def admin_get_user_consent_history(
    user_id: str,
    consent_code: str | None = Query(None),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    history = await get_consent_history(db, user_id, consent_code=consent_code)
    return success_response("CONSENT.ADMIN.HISTORY", {"user_id": user_id, "history": history})


@router.get("/dpa")
async def get_dpa_catalog(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    agreements = await list_dpa(db)
    return success_response("DPA.LIST", {"agreements": agreements})


@router.post("/dpa")
async def create_dpa_route(
    body: CreateDPARequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    agreement = await create_dpa(db, created_by=admin.id, **body.model_dump())
    return success_response("DPA.CREATE", agreement)


@router.post("/dpa/{version}/accept")
async def accept_dpa_route(
    version: str,
    body: AcceptDPARequest,
    request: Request,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    result = await accept_dpa(
        db,
        version=version,
        accepted_by_user_id=user.id,
        team_id=body.team_id,
        ip_address=get_client_ip(request, default=None),
        user_agent=request.headers.get("user-agent"),
    )
    return success_response("DPA.ACCEPT", result)


@router.get("/dpa/acceptances")
async def list_dpa_acceptance_route(
    team_id: str | None = Query(None),
    user_id: str | None = Query(None),
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    rows = await list_dpa_acceptances(db, team_id=team_id, user_id=user_id)
    return success_response("DPA.ACCEPTANCES", {"acceptances": rows, "count": len(rows)})


@router.get("/compliance/status")
async def compliance_status_route(
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await get_compliance_status(db)
    return success_response("COMPLIANCE.STATUS.GET", result)


@router.put("/compliance/status")
async def compliance_status_update_route(
    body: ComplianceStatusRequest,
    admin: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    result = await set_compliance_status(db, updated_by=admin.id, **body.model_dump())
    return success_response("COMPLIANCE.STATUS.SET", result)
