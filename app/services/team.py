import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone

from models.team import Team, TeamMember, Invite
from models.user import User
from utils.security import generate_invite_token, hash_token
from utils.errors import NotFoundError, ConflictError, ForbiddenError, ValidationError


ROLE_RANK = {"owner": 4, "admin": 3, "member": 2, "viewer": 1}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


async def create_team(db: AsyncSession, owner_id: str, name: str, slug: str | None = None,
                       description: str | None = None, plan: str = "free", max_members: int = 5) -> Team:
    if not slug:
        slug = slugify(name)

    existing = await db.execute(select(Team).where(Team.slug == slug))
    if existing.scalar_one_or_none():
        raise ConflictError(f"Team slug '{slug}' already taken")

    team = Team(name=name, slug=slug, description=description, owner_id=owner_id, plan=plan, max_members=max_members)
    # teams.slug is unique; the SELECT pre-check above catches the common case, but
    # a concurrent create can win the slug race after the check. The losing insert
    # must surface as a clean 409, not an uncaught IntegrityError -> INTERNAL_ERROR
    # (NXT-39). Savepoint rolls back only the failed insert.
    try:
        async with db.begin_nested():
            db.add(team)
            await db.flush()
    except IntegrityError:
        raise ConflictError(f"Team slug '{slug}' already taken")

    member = TeamMember(team_id=team.id, user_id=owner_id, role="owner")
    db.add(member)
    await db.flush()
    await db.refresh(team)
    return team


async def get_team(db: AsyncSession, team_id: str | None = None, slug: str | None = None,
                   requester=None) -> Team:
    if team_id:
        result = await db.execute(select(Team).where(Team.id == team_id))
    elif slug:
        result = await db.execute(select(Team).where(Team.slug == slug))
    else:
        raise ValidationError("team_id or slug required")
    team = result.scalar_one_or_none()
    if not team:
        raise NotFoundError("Team", team_id or slug or "")
    if requester is not None and not getattr(requester, "is_superadmin", False):
        try:
            await _require_team_role(db, team.id, str(requester.id), min_role="viewer")
        except NotFoundError as exc:
            # Return an identical 404 (not 403) so a non-member cannot distinguish
            # "exists but not yours" from "does not exist" (NXT-40 existence oracle).
            raise NotFoundError("Team", team_id or slug or "") from exc
    return team


async def update_team(db: AsyncSession, team_id: str, user_id: str, **kwargs) -> Team:
    team = await get_team(db, team_id=team_id)
    await _require_team_role(db, team_id, user_id, min_role="admin")

    for field in ("name", "description", "plan", "max_members", "settings"):
        if field in kwargs and kwargs[field] is not None:
            setattr(team, field, kwargs[field])

    await db.flush()
    await db.refresh(team)
    return team


async def delete_team(db: AsyncSession, team_id: str, user_id: str) -> None:
    team = await get_team(db, team_id=team_id)
    await _require_team_role(db, team_id, user_id, min_role="owner")
    await db.delete(team)
    await db.flush()


async def list_user_teams(db: AsyncSession, user_id: str) -> list[dict]:
    stmt = (
        select(Team, TeamMember.role)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .where(TeamMember.user_id == user_id)
        .order_by(Team.name)
    )
    result = await db.execute(stmt)
    rows = result.all()

    # Single grouped COUNT for all of the user's teams (was N+1).
    team_ids = [team.id for team, _ in rows]
    member_counts: dict = {}
    if team_ids:
        count_rows = await db.execute(
            select(TeamMember.team_id, func.count(TeamMember.id))
            .where(TeamMember.team_id.in_(team_ids))
            .group_by(TeamMember.team_id)
        )
        member_counts = {tid: cnt for tid, cnt in count_rows.all()}

    teams = []
    for team, role in rows:
        teams.append({
            "id": team.id, "name": team.name, "slug": team.slug,
            "description": team.description, "owner_id": team.owner_id,
            "plan": team.plan, "max_members": team.max_members,
            "my_role": role, "member_count": member_counts.get(team.id, 0),
            "created_at": team.created_at.isoformat() if team.created_at else None,
            "updated_at": team.updated_at.isoformat() if team.updated_at else None,
        })
    return teams


async def list_all_teams(db: AsyncSession, page: int = 1, per_page: int = 50, **_) -> dict:
    total_result = await db.execute(select(func.count(Team.id)))
    total = total_result.scalar() or 0

    stmt = select(Team).order_by(Team.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(stmt)
    teams = result.scalars().all()
    return {"items": teams, "total": total, "page": page, "per_page": per_page}


async def invite_member(db: AsyncSession, team_id: str, inviter_id: str, email: str, role: str = "member") -> dict:
    await _require_team_role(db, team_id, inviter_id, min_role="admin")

    team = await get_team(db, team_id=team_id)
    count_result = await db.execute(select(func.count(TeamMember.id)).where(TeamMember.team_id == team_id))
    count = count_result.scalar() or 0
    if count >= team.max_members:
        raise ValidationError("Team is at maximum capacity")

    # Check if user already a member
    user_result = await db.execute(select(User).where(User.email == email))
    user = user_result.scalar_one_or_none()
    if user:
        existing = await db.execute(
            select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user.id)
        )
        if existing.scalar_one_or_none():
            raise ConflictError("User is already a team member")

    raw_token, token_hash = generate_invite_token()
    invite = Invite(
        team_id=team_id, email=email, role=role, invited_by=inviter_id,
        token_hash=token_hash, expires_at=(datetime.now(timezone.utc) + timedelta(days=7)).replace(tzinfo=None),
    )
    db.add(invite)
    await db.flush()
    return {"token": raw_token, "invite_id": invite.id}


async def accept_invite(db: AsyncSession, token: str, user_id: str) -> dict:
    token_hash = hash_token(token)
    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(Invite).where(
            Invite.token_hash == token_hash,
            Invite.accepted == False,
            Invite.expires_at > now_naive,
        )
    )
    invite = result.scalar_one_or_none()
    if not invite:
        raise NotFoundError("Invite", "invalid or expired")

    # The invite belongs to the invited address: a leaked or forwarded token
    # must not let a different account join with the invited role.
    accepting = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if (
        accepting is None
        or (accepting.email or "").strip().lower() != (invite.email or "").strip().lower()
    ):
        raise NotFoundError("Invite", "invalid or expired")

    # Enforce team capacity at acceptance time. invite_member only checks
    # capacity at invite-creation; many invites issued under cap (or
    # concurrent accepts) would otherwise overflow max_members. Lock the
    # team row to serialize concurrent acceptances.
    team_row = await db.execute(
        select(Team).where(Team.id == invite.team_id).with_for_update()
    )
    team = team_row.scalar_one_or_none()
    if team is not None:
        member_count = await db.execute(
            select(func.count(TeamMember.id)).where(TeamMember.team_id == invite.team_id)
        )
        if (member_count.scalar() or 0) >= team.max_members:
            raise ValidationError("Team is at maximum capacity")

    invite.accepted = True
    member = TeamMember(
        team_id=invite.team_id, user_id=user_id,
        role=invite.role, invited_by=invite.invited_by,
    )
    db.add(member)
    await db.flush()
    return {"team_id": invite.team_id, "role": invite.role, "member_id": member.id}


async def remove_member(db: AsyncSession, team_id: str, user_id: str, remover_id: str) -> None:
    target = await _get_member(db, team_id, user_id)
    if target.role == "owner":
        raise ForbiddenError("Cannot remove team owner")

    remover = await _get_member(db, team_id, remover_id)
    if ROLE_RANK.get(remover.role, 0) <= ROLE_RANK.get(target.role, 0) and remover.role != "owner":
        raise ForbiddenError("Insufficient role to remove this member")

    await db.delete(target)
    await db.flush()


async def update_member_role(db: AsyncSession, team_id: str, user_id: str, role: str, updater_id: str) -> dict:
    if role not in ("admin", "member", "viewer"):
        raise ValidationError("Role must be admin, member, or viewer")

    target = await _get_member(db, team_id, user_id)
    if target.role == "owner":
        raise ForbiddenError("Cannot change owner role")

    updater = await _get_member(db, team_id, updater_id)
    if ROLE_RANK.get(updater.role, 0) <= ROLE_RANK.get(target.role, 0) and updater.role != "owner":
        raise ForbiddenError("Insufficient role to update this member")

    target.role = role
    await db.flush()
    return {"user_id": user_id, "team_id": team_id, "role": role}


async def list_members(db: AsyncSession, team_id: str, page: int = 1, per_page: int = 50,
                       requester=None) -> dict:
    if requester is not None and not getattr(requester, "is_superadmin", False):
        try:
            await _require_team_role(db, team_id, str(requester.id), min_role="member")
        except NotFoundError as exc:
            raise ForbiddenError("Requires team membership") from exc
    total_result = await db.execute(
        select(func.count(TeamMember.id)).where(TeamMember.team_id == team_id)
    )
    total = total_result.scalar() or 0

    stmt = (
        select(TeamMember, User.email, User.display_name)
        .join(User, User.id == TeamMember.user_id)
        .where(TeamMember.team_id == team_id)
        .offset((page - 1) * per_page).limit(per_page)
    )
    result = await db.execute(stmt)
    members = []
    for m, email, display_name in result.all():
        members.append({
            "id": m.id, "team_id": m.team_id, "user_id": m.user_id,
            "role": m.role, "joined_at": m.joined_at.isoformat() if m.joined_at else None,
            "user_email": email, "user_display_name": display_name,
        })
    return {"items": members, "total": total, "page": page, "per_page": per_page}


async def _get_member(db: AsyncSession, team_id: str, user_id: str) -> TeamMember:
    result = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    member = result.scalar_one_or_none()
    if not member:
        raise NotFoundError("TeamMember", f"{team_id}/{user_id}")
    return member


async def _require_team_role(db: AsyncSession, team_id: str, user_id: str, min_role: str = "member") -> TeamMember:
    member = await _get_member(db, team_id, user_id)
    if ROLE_RANK.get(member.role, 0) < ROLE_RANK.get(min_role, 0):
        raise ForbiddenError(f"Requires {min_role} role or higher")
    return member
