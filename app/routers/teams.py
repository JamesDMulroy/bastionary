"""REST team and member routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from middleware.auth import require_user, require_superadmin
from models.user import User
import services.team as team_svc
from schemas.team import (
    TeamCreateParams, TeamUpdateParams, InviteParams,
    AcceptInviteParams, UpdateMemberRoleParams,
)
from utils.errors import BastionError, api_error, error_response, success_response

router = APIRouter(prefix="/teams", tags=["teams"])


@router.post("/")
async def create_team(body: TeamCreateParams, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        # Plan and seat limit are set by billing or a superadmin, never by the caller.
        locked = set() if user.is_superadmin else {"plan", "max_members"}
        team = await team_svc.create_team(db, user.id, **body.model_dump(exclude=locked))
        return success_response("TEAM.CREATE", {
            "id": team.id, "name": team.name, "slug": team.slug,
        })
    except BastionError as e:
        return error_response("TEAM.CREATE", e.code, e.message)


@router.get("/{team_id}")
async def get_team(team_id: str, user: User = Depends(require_user),
                   db: AsyncSession = Depends(get_db)):
    try:
        team = await team_svc.get_team(db, team_id=team_id, requester=user)
        return success_response("TEAM.GET", {
            "id": team.id, "name": team.name, "slug": team.slug,
            "description": team.description, "plan": team.plan,
        })
    except BastionError as e:
        return api_error("TEAM.GET", e)


@router.patch("/{team_id}")
async def update_team(team_id: str, body: TeamUpdateParams,
                      user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        # covers: BAS-022
        team = await team_svc.update_team(
            db, team_id, user.id,
            **body.model_dump(
                exclude_none=True,
                exclude={"team_id"} if getattr(user, "is_superadmin", False) else {"team_id", "plan", "max_members"},
            ),
        )
        return success_response("TEAM.UPDATE", {"id": team.id, "name": team.name})
    except BastionError as e:
        return error_response("TEAM.UPDATE", e.code, e.message)


@router.delete("/{team_id}")
async def delete_team(team_id: str, user: User = Depends(require_user),
                      db: AsyncSession = Depends(get_db)):
    try:
        await team_svc.delete_team(db, team_id, user.id)
        return success_response("TEAM.DELETE", {"deleted": True})
    except BastionError as e:
        return error_response("TEAM.DELETE", e.code, e.message)


@router.get("/")
async def list_user_teams(user: User = Depends(require_user),
                          db: AsyncSession = Depends(get_db)):
    try:
        teams = await team_svc.list_user_teams(db, user.id)
        return success_response("TEAM.LIST", teams)
    except BastionError as e:
        return error_response("TEAM.LIST", e.code, e.message)


@router.get("/all")
async def list_all_teams(
    page: int = Query(1), per_page: int = Query(50),
    user: User = Depends(require_superadmin),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await team_svc.list_all_teams(db, page=page, per_page=per_page)
        return success_response("TEAM.LIST_ALL", result)
    except BastionError as e:
        return error_response("TEAM.LIST_ALL", e.code, e.message)


@router.post("/{team_id}/members/invite")
async def invite_member(team_id: str, body: InviteParams,
                        user: User = Depends(require_user),
                        db: AsyncSession = Depends(get_db)):
    try:
        result = await team_svc.invite_member(
            db, team_id, user.id, body.email, body.role if hasattr(body, "role") else "member"
        )
        return success_response("MEMBER.INVITE", result)
    except BastionError as e:
        return error_response("MEMBER.INVITE", e.code, e.message)


@router.post("/invites/accept")
async def accept_invite(body: AcceptInviteParams, user: User = Depends(require_user),
                        db: AsyncSession = Depends(get_db)):
    # covers: TEAM-INVITE-ACCEPT
    try:
        member = await team_svc.accept_invite(db, body.token, user.id)
        return success_response("MEMBER.ACCEPT", {
            "team_id": member["team_id"], "user_id": user.id, "role": member["role"],
        })
    except BastionError as e:
        return error_response("MEMBER.ACCEPT", e.code, e.message)


@router.delete("/{team_id}/members/{user_id}")
async def remove_member(team_id: str, user_id: str, user: User = Depends(require_user),
                        db: AsyncSession = Depends(get_db)):
    try:
        await team_svc.remove_member(db, team_id, user_id, user.id)
        return success_response("MEMBER.REMOVE", {"removed": True})
    except BastionError as e:
        return error_response("MEMBER.REMOVE", e.code, e.message)


@router.patch("/{team_id}/members/{user_id}/role")
async def update_member_role(team_id: str, user_id: str, body: UpdateMemberRoleParams,
                             user: User = Depends(require_user),
                             db: AsyncSession = Depends(get_db)):
    try:
        member = await team_svc.update_member_role(
            db, team_id, user_id, body.role, user.id
        )
        return success_response("MEMBER.UPDATE_ROLE", {
            "team_id": member.team_id, "user_id": member.user_id, "role": member.role,
        })
    except BastionError as e:
        return error_response("MEMBER.UPDATE_ROLE", e.code, e.message)


@router.get("/{team_id}/members")
async def list_members(team_id: str, page: int = Query(1), per_page: int = Query(50),
                       user: User = Depends(require_user),
                       db: AsyncSession = Depends(get_db)):
    try:
        result = await team_svc.list_members(db, team_id, page=page, per_page=per_page, requester=user)
        return success_response("MEMBER.LIST", result)
    except BastionError as e:
        return api_error("MEMBER.LIST", e)
