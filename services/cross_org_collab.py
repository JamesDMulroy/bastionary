"""Cross-organization collaboration service.

Manages invitations, project membership, and sharing across organization
boundaries. State is persisted in Organization.metadata_json pending a
dedicated data model (tracked as future work).
"""

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.organization import Organization
from models.user import User
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.cross_org_collab")


async def _get_org(db: AsyncSession, org_id: str) -> Organization:
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)
    return org


async def _get_user_by_email(db: AsyncSession, email: str) -> User:
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User", email)
    return user


# ── Invitations ───────────────────────────────────────────────────────────────

async def invite_user(db: AsyncSession, user_email: str, org_id: str) -> dict:
    """Record a pending cross-org invitation for *user_email* to join *org_id*."""
    target = await _get_user_by_email(db, user_email)
    org = await _get_org(db, org_id)

    meta = org.metadata_json or {}
    members: set[str] = set(meta.get("members", []))
    if target.id in members:
        raise ValidationError("User is already a member of the organization")

    invites: set[str] = set(meta.get("pending_invites", []))
    if target.id in invites:
        raise ValidationError("User already has a pending invitation")

    invites.add(target.id)
    meta["pending_invites"] = sorted(invites)
    org.metadata_json = meta
    await db.flush()
    logger.info("cross_org_invite org_id=%s user_id=%s", org_id, target.id)
    return {"invited": True, "user_id": target.id, "organization_id": org_id}


async def accept_invitation(db: AsyncSession, user_id: str, org_id: str) -> dict:
    """Move *user_id* from pending_invites to members in *org_id*."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    invites: list[str] = meta.get("pending_invites", [])
    if user_id not in invites:
        raise ValidationError("No pending invitation found for user")

    meta["pending_invites"] = [i for i in invites if i != user_id]
    members: list[str] = meta.get("members", [])
    if user_id not in members:
        members.append(user_id)
    meta["members"] = members
    org.metadata_json = meta
    await db.flush()
    logger.info("cross_org_accept org_id=%s user_id=%s", org_id, user_id)
    return {"accepted": True, "user_id": user_id, "organization_id": org_id}


async def reject_invitation(db: AsyncSession, user_id: str, org_id: str) -> dict:
    """Remove *user_id* from pending_invites without adding to members."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    invites: list[str] = meta.get("pending_invites", [])
    if user_id not in invites:
        raise ValidationError("No pending invitation found for user")

    meta["pending_invites"] = [i for i in invites if i != user_id]
    org.metadata_json = meta
    await db.flush()
    return {"rejected": True, "user_id": user_id, "organization_id": org_id}


async def list_invitations(db: AsyncSession, user_id: str) -> list[dict]:
    """Return all organizations that have a pending invitation for *user_id*."""
    result = await db.execute(select(Organization))
    orgs = result.scalars().all()
    invitations = []
    for org in orgs:
        meta = org.metadata_json or {}
        if user_id in meta.get("pending_invites", []):
            invitations.append({"organization_id": org.id, "name": org.name, "slug": org.slug})
    return invitations


# ── Projects (persisted in organization metadata_json under "projects") ───────

async def create_project(db: AsyncSession, project_name: str, org_id: str) -> dict:
    """Create a named project within *org_id*."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    projects: list[dict] = meta.get("projects", [])

    if any(p["name"] == project_name for p in projects):
        raise ValidationError(f"Project '{project_name}' already exists in this organization")

    project_id = str(uuid.uuid4())
    projects.append({"id": project_id, "name": project_name, "members": []})
    meta["projects"] = projects
    org.metadata_json = meta
    await db.flush()
    return {"project_id": project_id, "name": project_name, "organization_id": org_id}


def _find_project(projects: list[dict], project_id: str) -> dict | None:
    return next((p for p in projects if p["id"] == project_id), None)


async def join_project(db: AsyncSession, user_id: str, project_id: str, org_id: str) -> dict:
    """Add *user_id* to a project's member list."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    projects: list[dict] = meta.get("projects", [])
    project = _find_project(projects, project_id)
    if not project:
        raise NotFoundError("Project", project_id)

    if user_id not in project.get("members", []):
        project.setdefault("members", []).append(user_id)
    meta["projects"] = projects
    org.metadata_json = meta
    await db.flush()
    return {"joined": True, "user_id": user_id, "project_id": project_id}


async def leave_project(db: AsyncSession, user_id: str, project_id: str, org_id: str) -> dict:
    """Remove *user_id* from a project."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    projects: list[dict] = meta.get("projects", [])
    project = _find_project(projects, project_id)
    if not project:
        raise NotFoundError("Project", project_id)

    project["members"] = [m for m in project.get("members", []) if m != user_id]
    meta["projects"] = projects
    org.metadata_json = meta
    await db.flush()
    return {"left": True, "user_id": user_id, "project_id": project_id}


async def list_projects(db: AsyncSession, user_id: str, org_id: str) -> list[dict]:
    """List projects in *org_id* that *user_id* is a member of."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    return [
        {"id": p["id"], "name": p["name"], "member_count": len(p.get("members", []))}
        for p in meta.get("projects", [])
        if user_id in p.get("members", [])
    ]


async def share_project(db: AsyncSession, project_id: str, user_email: str, org_id: str) -> dict:
    """Grant an existing user access to a project by email."""
    target = await _get_user_by_email(db, user_email)
    return await join_project(db, target.id, project_id, org_id)


async def unshare_project(db: AsyncSession, project_id: str, user_email: str, org_id: str) -> dict:
    """Revoke a user's access to a project."""
    target = await _get_user_by_email(db, user_email)
    return await leave_project(db, target.id, project_id, org_id)


async def get_project_details(db: AsyncSession, project_id: str, org_id: str) -> dict:
    """Return metadata for a specific project."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    project = _find_project(meta.get("projects", []), project_id)
    if not project:
        raise NotFoundError("Project", project_id)
    return {
        "id": project["id"],
        "name": project["name"],
        "members": project.get("members", []),
        "organization_id": org_id,
    }


async def update_project_details(
    db: AsyncSession, project_id: str, org_id: str, name: str | None = None
) -> dict:
    """Update mutable project fields."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    projects: list[dict] = meta.get("projects", [])
    project = _find_project(projects, project_id)
    if not project:
        raise NotFoundError("Project", project_id)

    if name is not None:
        project["name"] = name
    meta["projects"] = projects
    org.metadata_json = meta
    await db.flush()
    return {"updated": True, "project_id": project_id}


async def delete_project(db: AsyncSession, project_id: str, org_id: str) -> dict:
    """Remove a project from an organization."""
    org = await _get_org(db, org_id)
    meta = org.metadata_json or {}
    projects: list[dict] = meta.get("projects", [])
    if not _find_project(projects, project_id):
        raise NotFoundError("Project", project_id)

    meta["projects"] = [p for p in projects if p["id"] != project_id]
    org.metadata_json = meta
    await db.flush()
    return {"deleted": True, "project_id": project_id}
