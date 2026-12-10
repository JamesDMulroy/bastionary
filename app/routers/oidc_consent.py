"""OIDC / OAuth consent screen routes.

Endpoints the frontend consent UI calls to:
  - Show what an app is requesting
  - Approve scopes (with optional "remember me")
  - List/revoke remembered grants

Separate from the GDPR consent router at /consent — this one is purely
for OAuth authorization flow consent screens.
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
from services.oidc_consent import (
    get_consent_prompt,
    approve_consent,
    list_consent_grants,
    revoke_consent_grant,
    check_existing_grant,
)

router = APIRouter(prefix="/oidc/consent", tags=["oidc-consent"])


# ── Request bodies ────────────────────────────────────────────────────────────

class ApproveConsentRequest(BaseModel):
    client_id: str
    scopes: list[str] = Field(default_factory=list)
    remember: bool = True
    ttl_days: int | None = Field(
        None,
        description="Optional days until the remembered grant expires. None = no expiry.",
    )


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/")
async def consent_prompt(
    client_id: str = Query(..., description="OIDC client_id requesting access"),
    client_name: str = Query("", description="Human-readable app name shown to user"),
    scope: str = Query("openid", description="Space-separated list of requested scopes"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Return consent prompt data for the requested client and scopes.

    The frontend renders the consent screen from this response.
    If ``all_previously_approved`` is true, the UI can proceed without showing a prompt.
    """
    try:
        requested_scopes = scope.split()
        prompt = await get_consent_prompt(
            db,
            user_id=user.id,
            client_id=client_id,
            client_name=client_name or client_id,
            requested_scopes=requested_scopes,
        )
        return success_response("OIDC.CONSENT.PROMPT", prompt)
    except BastionError as e:
        return error_response("OIDC.CONSENT.PROMPT", e.code, e.message)


@router.post("/approve")
async def approve(
    body: ApproveConsentRequest,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Approve the requested scopes for the given client.

    Creates or updates a remembered consent grant. The OIDC authorize flow
    checks this grant to decide whether to skip the consent screen on future logins.
    """
    try:
        grant = await approve_consent(
            db,
            user_id=user.id,
            client_id=body.client_id,
            approved_scopes=body.scopes,
            remember=body.remember,
            ttl_days=body.ttl_days,
        )
        return success_response("OIDC.CONSENT.APPROVE", grant)
    except BastionError as e:
        return error_response("OIDC.CONSENT.APPROVE", e.code, e.message)


@router.get("/grants")
async def list_grants(
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all active remembered consent grants for the current user.

    Used by the account settings page so users can see which apps they've
    authorized and revoke access.
    """
    try:
        grants = await list_consent_grants(db, user_id=user.id)
        return success_response("OIDC.CONSENT.GRANTS", {"grants": grants, "count": len(grants)})
    except BastionError as e:
        return error_response("OIDC.CONSENT.GRANTS", e.code, e.message)


@router.delete("/grants/{client_id}")
async def revoke_grant(
    client_id: str,
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke a remembered consent grant for a specific client.

    After revocation the user will see the consent screen again on the next
    authorization request from that client.
    """
    try:
        revoked = await revoke_consent_grant(db, user_id=user.id, client_id=client_id)
        if not revoked:
            return error_response(
                "OIDC.CONSENT.REVOKE", "NOT_FOUND",
                f"No active grant found for client '{client_id}'"
            )
        return success_response(
            "OIDC.CONSENT.REVOKE",
            {"revoked": True, "client_id": client_id},
        )
    except BastionError as e:
        return error_response("OIDC.CONSENT.REVOKE", e.code, e.message)


@router.get("/check")
async def check_grant(
    client_id: str = Query(...),
    scope: str = Query("openid"),
    user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Check whether the current user has a remembered grant covering the given scopes.

    Internal helper called by the OIDC authorize endpoint to decide whether
    to redirect directly or show the consent screen.
    Returns ``skip_consent: true`` when all scopes are already approved and
    the grant is still active.
    """
    try:
        required_scopes = scope.split()
        result = await check_existing_grant(db, user.id, client_id, required_scopes)
        return success_response("OIDC.CONSENT.CHECK", result)
    except BastionError as e:
        return error_response("OIDC.CONSENT.CHECK", e.code, e.message)
