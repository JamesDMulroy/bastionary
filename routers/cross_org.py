"""Cross-organization collaboration routes.

Exposes the full cross_org_collab service surface:
  - Invite / accept / reject / list invitations
  - Leave an organization
  - Create / list / join / leave / share / get / update / delete projects
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user
from models.user import User
from utils.errors import BastionError, error_response, success_response
import services.cross_org_collab as svc

router = APIRouter(prefix="/cross-org", tags=["organizations", "cross-org"])


# ── Request models ────────────────────────────────────────────────────────────

class InviteUserParams(BaseModel):
    email: EmailStr
    organization_id: str = Field(..., min_length=1, max_length=36)


class AcceptRejectInviteParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)


class LeaveOrgParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)


class CreateProjectParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)
    name: str = Field(..., min_length=1, max_length=128)


class ProjectOrgParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)
    project_id: str = Field(..., min_length=1, max_length=36)


class ShareProjectParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)
    project_id: str = Field(..., min_length=1, max_length=36)
    email: EmailStr


class UpdateProjectParams(BaseModel):
    organization_id: str = Field(..., min_length=1, max_length=36)
    project_id: str = Field(..., min_length=1, max_length=36)
    name: str | None = Field(None, min_length=1, max_length=128)


# ── Invitation endpoints ──────────────────────────────────────────────────────

@router.post("/invite")
async def invite_user(
    body: InviteUserParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Invite an existing user (by email) into an organization."""
    try:
        result = await svc.invite_user(db, str(body.email), body.organization_id)
        return success_response("CROSS_ORG.INVITE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.INVITE", e.code, e.message)


@router.post("/invitations/accept")
async def accept_invitation(
    body: AcceptRejectInviteParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Accept a pending cross-org invitation for the authenticated user."""
    try:
        result = await svc.accept_invitation(db, current_user.id, body.organization_id)
        return success_response("CROSS_ORG.ACCEPT", result)
    except BastionError as e:
        return error_response("CROSS_ORG.ACCEPT", e.code, e.message)


@router.post("/invitations/reject")
async def reject_invitation(
    body: AcceptRejectInviteParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Reject a pending cross-org invitation for the authenticated user."""
    try:
        result = await svc.reject_invitation(db, current_user.id, body.organization_id)
        return success_response("CROSS_ORG.REJECT", result)
    except BastionError as e:
        return error_response("CROSS_ORG.REJECT", e.code, e.message)


@router.get("/invitations")
async def list_invitations(
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List all pending cross-org invitations for the authenticated user."""
    try:
        result = await svc.list_invitations(db, current_user.id)
        return success_response("CROSS_ORG.LIST_INVITATIONS", {"invitations": result})
    except BastionError as e:
        return error_response("CROSS_ORG.LIST_INVITATIONS", e.code, e.message)


@router.post("/leave")
async def leave_organization(
    body: LeaveOrgParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove the authenticated user from an organization they belong to."""
    from sqlalchemy import select
    from models.organization import Organization
    from utils.errors import NotFoundError, ValidationError

    try:
        org_result = await db.execute(
            select(Organization).where(Organization.id == body.organization_id)
        )
        org = org_result.scalar_one_or_none()
        if not org:
            raise NotFoundError("Organization", body.organization_id)

        meta = org.metadata_json or {}
        members = list(meta.get("members", []))
        if current_user.id not in members:
            raise ValidationError("User is not a member of the organization")

        meta["members"] = [m for m in members if m != current_user.id]
        org.metadata_json = meta
        await db.flush()

        return success_response(
            "CROSS_ORG.LEAVE",
            {"left": True, "user_id": current_user.id, "organization_id": org.id},
        )
    except BastionError as e:
        return error_response("CROSS_ORG.LEAVE", e.code, e.message)


# ── Project endpoints ─────────────────────────────────────────────────────────

@router.post("/projects")
async def create_project(
    body: CreateProjectParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a named project within an organization."""
    try:
        result = await svc.create_project(db, body.name, body.organization_id)
        return success_response("CROSS_ORG.PROJECT_CREATE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_CREATE", e.code, e.message)


@router.get("/projects")
async def list_projects(
    organization_id: str,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """List projects the authenticated user is a member of in an organization."""
    try:
        result = await svc.list_projects(db, current_user.id, organization_id)
        return success_response("CROSS_ORG.PROJECTS_LIST", {"projects": result})
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECTS_LIST", e.code, e.message)


@router.post("/projects/join")
async def join_project(
    body: ProjectOrgParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Join a project in an organization."""
    try:
        result = await svc.join_project(db, current_user.id, body.project_id, body.organization_id)
        return success_response("CROSS_ORG.PROJECT_JOIN", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_JOIN", e.code, e.message)


@router.post("/projects/leave")
async def leave_project(
    body: ProjectOrgParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Leave a project in an organization."""
    try:
        result = await svc.leave_project(db, current_user.id, body.project_id, body.organization_id)
        return success_response("CROSS_ORG.PROJECT_LEAVE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_LEAVE", e.code, e.message)


@router.post("/projects/share")
async def share_project(
    body: ShareProjectParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Grant an existing user access to a project by email."""
    try:
        result = await svc.share_project(db, body.project_id, str(body.email), body.organization_id)
        return success_response("CROSS_ORG.PROJECT_SHARE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_SHARE", e.code, e.message)


@router.post("/projects/unshare")
async def unshare_project(
    body: ShareProjectParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke a user's access to a project."""
    try:
        result = await svc.unshare_project(db, body.project_id, str(body.email), body.organization_id)
        return success_response("CROSS_ORG.PROJECT_UNSHARE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_UNSHARE", e.code, e.message)


@router.get("/projects/{project_id}")
async def get_project(
    project_id: str,
    organization_id: str,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Get details for a specific project."""
    try:
        result = await svc.get_project_details(db, project_id, organization_id)
        return success_response("CROSS_ORG.PROJECT_GET", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_GET", e.code, e.message)


@router.put("/projects/{project_id}")
async def update_project(
    project_id: str,
    body: UpdateProjectParams,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a project's metadata."""
    try:
        result = await svc.update_project_details(
            db, project_id, body.organization_id, name=body.name
        )
        return success_response("CROSS_ORG.PROJECT_UPDATE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_UPDATE", e.code, e.message)


@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: str,
    organization_id: str,
    current_user: User = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a project from an organization."""
    try:
        result = await svc.delete_project(db, project_id, organization_id)
        return success_response("CROSS_ORG.PROJECT_DELETE", result)
    except BastionError as e:
        return error_response("CROSS_ORG.PROJECT_DELETE", e.code, e.message)
