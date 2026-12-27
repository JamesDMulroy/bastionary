"""Permission service — role CRUD, permission checking, role assignment.

Mutation boundary:
- Every role mutation requires an active caller and the management capability
  in the target scope. A team assignment cannot authorize global operations.
- Grant checks use the same target scope and reject missing/string callers.
- The existing platform-superadmin policy is retained here; the separate review
  findings on its direct-deny model and documented global scope remain open.
- The permission code ``sys.admin`` is special: it can ONLY be granted by a
  superadmin (``User.is_superadmin == True``). Holding the ``sys.admin``
  permission yourself is NOT sufficient — this prevents the
  "create-a-role-with-sys.admin-then-self-assign" escalation chain.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, delete

from models.permission import Role, Permission, RolePermission, UserRole
from models.user import User
from models.team import Team, TeamMember
from utils.errors import NotFoundError, ConflictError, ForbiddenError


SYS_ADMIN_CODE = "sys.admin"


# covers: BAS-022
async def _active_caller(db: AsyncSession, caller: User | None) -> User:
    if not isinstance(caller, User):
        raise ForbiddenError("An authenticated caller is required")
    current = (await db.execute(
        select(User).where(User.id == caller.id).execution_options(populate_existing=True)
    )).scalar_one_or_none()
    if current is None or not current.is_active:
        raise ForbiddenError("An active caller is required")
    return current


# covers: BAS-022
async def _require_team_membership(db: AsyncSession, user: User, team_id: str | None) -> None:
    if team_id is None:
        return
    if (await db.execute(select(Team.id).where(Team.id == team_id))).scalar_one_or_none() is None:
        raise NotFoundError("Team")
    # Preserve the existing platform-superadmin policy; this does not establish
    # full canonical deny-wins resolution or the platform-role ADR.
    if user.is_superadmin:
        return
    member = (await db.execute(select(TeamMember.id).where(
        TeamMember.team_id == team_id, TeamMember.user_id == user.id
    ))).scalar_one_or_none()
    if member is None:
        raise NotFoundError("Team")


def ensure_can_view_user(viewer: User, user_id: str) -> None:
    """A caller may read only their own roles and permissions, unless superadmin."""
    if str(user_id) != str(viewer.id) and not viewer.is_superadmin:
        raise ForbiddenError("Cannot view another user's permissions")


async def ensure_can_view_team_roles(db: AsyncSession, viewer: User, team_id: str | None) -> None:
    """Team-scoped roles are visible to members of that team only."""
    await _require_team_membership(db, viewer, team_id)


# covers: BAS-022
async def _scope_codes(db: AsyncSession, user_id: str, team_id: str | None) -> set[str]:
    stmt = (select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id,
                   or_(Role.team_id.is_(None), Role.team_id == UserRole.team_id)))
    if team_id is None:
        stmt = stmt.where(UserRole.team_id.is_(None), Role.team_id.is_(None))
    else:
        stmt = stmt.where(or_(UserRole.team_id == team_id, UserRole.team_id.is_(None)))
    return set((await db.execute(stmt)).scalars().all())


# covers: BAS-022
async def _require_mutation_capability(db: AsyncSession, caller: User | None,
                                       code: str, team_id: str | None) -> User:
    current = await _active_caller(db, caller)
    await _require_team_membership(db, current, team_id)
    if not current.is_superadmin and code not in await _scope_codes(db, current.id, team_id):
        raise ForbiddenError("Capability required for this resource scope")
    return current


# covers: BAS-022
async def _role_for_mutation(db: AsyncSession, role_id: str, caller: User,
                             *, deleting: bool = False) -> tuple[Role, User]:
    """Authorize a scope before requesting its row lock; conceal denied roles."""
    current = await _active_caller(db, caller)
    scope = (await db.execute(
        select(Role.id, Role.team_id, Role.is_system).where(Role.id == role_id)
    )).one_or_none()
    if scope is None:
        raise NotFoundError("Role")
    try:
        current = await _require_mutation_capability(db, current, "role.manage", scope.team_id)
    except (ForbiddenError, NotFoundError):
        raise NotFoundError("Role") from None
    if scope.is_system:
        raise ForbiddenError("Cannot delete system roles" if deleting else "Cannot modify system roles")
    role = (await db.execute(
        select(Role).where(Role.id == role_id, Role.team_id == scope.team_id)
        .with_for_update().execution_options(populate_existing=True)
    )).scalar_one_or_none()
    if role is None:
        raise NotFoundError("Role")
    # A wait for an authorized row lock must not preserve a stale capability or
    # membership observation. Cross-writer PG serialization is a separate gate.
    try:
        current = await _require_mutation_capability(db, current, "role.manage", role.team_id)
    except (ForbiddenError, NotFoundError):
        raise NotFoundError("Role") from None
    return role, current


async def caller_can_grant(db: AsyncSession, caller: User | None,
                           target_permission_code: str, *, team_id: str | None = None) -> bool:
    """Return True iff *caller* may grant *target_permission_code* to anyone.

    Rules:
    - ``sys.admin`` may ONLY be granted by a superadmin.
    - Otherwise, superadmin always wins.
    - Otherwise, the caller must hold the capability in the target scope.
    """
    if not isinstance(caller, User):
        return False
    try:
        caller = await _active_caller(db, caller)
        await _require_team_membership(db, caller, team_id)
    except (ForbiddenError, NotFoundError):
        return False
    if target_permission_code == SYS_ADMIN_CODE:
        return bool(caller.is_superadmin)

    if caller.is_superadmin:
        return True

    return target_permission_code in await _scope_codes(db, caller.id, team_id)


async def _ensure_can_grant_codes(db: AsyncSession, caller: User | None,
                                  permission_codes: list[str], *, team_id: str | None = None) -> None:
    """Raise ForbiddenError if *caller* cannot grant every code in the list.

    Perf (NXT-37): fetch the caller's held-code set ONCE instead of one
    caller_can_grant() query per code (was N+1). The grant rules are preserved:
    superadmin may grant anything (incl. sys.admin); a non-superadmin may never
    grant sys.admin and may only grant codes they themselves currently hold.
    """
    caller = await _active_caller(db, caller)
    await _require_team_membership(db, caller, team_id)
    if caller.is_superadmin:
        # Superadmin may grant every code, including sys.admin.
        return
    # Non-superadmin: load the caller's held permission codes once.
    held = await _scope_codes(db, caller.id, team_id)
    for code in permission_codes:
        # sys.admin is grantable only by a superadmin (handled above); a
        # non-superadmin can never grant it even if they hold it.
        if code == SYS_ADMIN_CODE or code not in held:
            raise ForbiddenError(
                f"Caller may not grant permission '{code}' (insufficient privilege)"
            )


async def _role_permission_codes(db: AsyncSession, role_id: str) -> list[str]:
    result = await db.execute(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id == role_id)
    )
    return list(result.scalars().all())


async def create_role(db: AsyncSession, name: str, description: str | None = None,
                      team_id: str | None = None,
                      permission_codes: list[str] | None = None,
                      *, granted_by: User) -> Role:
    granted_by = await _require_mutation_capability(db, granted_by, "role.manage", team_id)
    # Authorization: caller must be allowed to grant every permission baked
    # into the new role. This blocks the "create role containing sys.admin
    # then self-assign" escalation path.
    if permission_codes:
        await _ensure_can_grant_codes(db, granted_by, permission_codes, team_id=team_id)

    result = await db.execute(
        select(Role).where(Role.name == name, Role.team_id == team_id)
    )
    if result.scalar_one_or_none():
        raise ConflictError(f"Role with name '{name}' already exists")

    role = Role(name=name, description=description or "", team_id=team_id)
    db.add(role)
    await db.flush()

    if permission_codes:
        result = await db.execute(
            select(Permission).where(Permission.code.in_(permission_codes))
        )
        for perm in result.scalars().all():
            db.add(RolePermission(role_id=role.id, permission_id=perm.id))
        await db.flush()

    await db.refresh(role)
    return role


async def get_role(db: AsyncSession, role_id: str) -> dict:
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise NotFoundError("Role", role_id)

    result = await db.execute(
        select(Permission.code).join(RolePermission).where(RolePermission.role_id == role.id)
    )
    perm_codes = result.scalars().all()

    return {
        "id": role.id, "name": role.name, "description": role.description,
        "is_system": role.is_system, "team_id": role.team_id,
        "permissions": list(perm_codes),
    }


async def update_role(db: AsyncSession, role_id: str, name: str | None = None,
                      description: str | None = None,
                      permission_codes: list[str] | None = None,
                      *, granted_by: User) -> Role:
    role, granted_by = await _role_for_mutation(db, role_id, granted_by)
    if role.is_system:
        raise ForbiddenError("Cannot modify system roles")

    # Authorization: caller must be allowed to grant every NEW permission
    # being added to the role. We compute the delta against the role's
    # current permission set so removals and unchanged codes are free.
    if permission_codes is not None:
        existing = set(await _role_permission_codes(db, role.id))
        added = [c for c in permission_codes if c not in existing]
        if added:
            await _ensure_can_grant_codes(db, granted_by, added, team_id=role.team_id)

    if name is not None:
        role.name = name
    if description is not None:
        role.description = description

    if permission_codes is not None:
        await db.execute(delete(RolePermission).where(RolePermission.role_id == role.id))
        if permission_codes:
            perm_rows = await db.execute(
                select(Permission.code, Permission.id).where(Permission.code.in_(permission_codes))
            )
            code_to_id = {code: pid for code, pid in perm_rows.all()}
            for code in permission_codes:
                pid = code_to_id.get(code)
                if pid:
                    db.add(RolePermission(role_id=role.id, permission_id=pid))
        await db.flush()

    await db.flush()
    return role


async def delete_role(db: AsyncSession, role_id: str, *, granted_by: User) -> None:
    role, granted_by = await _role_for_mutation(db, role_id, granted_by, deleting=True)
    if role.is_system:
        raise ForbiddenError("Cannot delete system roles")
    await db.delete(role)
    await db.flush()


async def list_roles(db: AsyncSession, team_id: str | None = None, 
                   page: int = 1, per_page: int = 50) -> dict:
    where_clause = (
        or_(Role.team_id == team_id, Role.team_id.is_(None)) if team_id
        else Role.team_id.is_(None)
    )

    total_result = await db.execute(select(func.count(Role.id)).where(where_clause))
    total = total_result.scalar()

    result = await db.execute(
        select(Role).where(where_clause).offset((page - 1) * per_page).limit(per_page)
    )
    roles = result.scalars().all()

    role_ids = [r.id for r in roles]
    perm_map: dict[str, list[str]] = {}
    if role_ids:
        perm_rows = await db.execute(
            select(RolePermission.role_id, Permission.code)
            .join(Permission, Permission.id == RolePermission.permission_id)
            .where(RolePermission.role_id.in_(role_ids))
        )
        for rid, code in perm_rows.all():
            perm_map.setdefault(rid, []).append(code)

    items = [
        {
            "id": role.id, "name": role.name, "description": role.description,
            "is_system": role.is_system, "team_id": role.team_id,
            "permissions": perm_map.get(role.id, []),
        }
        for role in roles
    ]

    return {"items": items, "total": total, "page": page, "per_page": per_page}


async def assign_role(db: AsyncSession, user_id: str, role_id: str,
                      team_id: str | None = None,
                      *, granted_by: User) -> UserRole:
    """Assign a role with an active caller and target-scoped capability."""
    granted_by = await _require_mutation_capability(db, granted_by, "perm.manage", team_id)
    user_result = await db.execute(select(User).where(User.id == user_id))
    target_user = user_result.scalar_one_or_none()
    if not target_user:
        raise NotFoundError("User")
    if team_id is not None:
        member = (await db.execute(select(TeamMember.id).where(
            TeamMember.team_id == team_id, TeamMember.user_id == user_id
        ))).scalar_one_or_none()
        if member is None:
            raise NotFoundError("User")

    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if role is None or (role.team_id is not None and role.team_id != team_id):
        raise NotFoundError("Role")

    codes = await _role_permission_codes(db, role.id)
    await _ensure_can_grant_codes(db, granted_by, codes, team_id=team_id)

    result = await db.execute(
        select(UserRole).where(
            UserRole.user_id == user_id, UserRole.role_id == role_id,
            UserRole.team_id == team_id,
        )
    )
    if result.scalar_one_or_none():
        raise ConflictError("Role already assigned to this user")

    ur = UserRole(user_id=user_id, role_id=role_id, team_id=team_id,
                  granted_by=granted_by.id)
    db.add(ur)
    await db.flush()
    await db.refresh(ur)
    return ur


async def remove_role(db: AsyncSession, user_id: str, role_id: str,
                      team_id: str | None = None, *, granted_by: User) -> None:
    granted_by = await _require_mutation_capability(db, granted_by, "perm.manage", team_id)
    scope = (await db.execute(
        select(Role.id, Role.team_id).where(Role.id == role_id)
    )).one_or_none()
    if scope is None or (scope.team_id is not None and scope.team_id != team_id):
        raise NotFoundError("Role")
    role = (await db.execute(
        select(Role).where(Role.id == role_id, Role.team_id == scope.team_id)
        .with_for_update().execution_options(populate_existing=True)
    )).scalar_one_or_none()
    if role is None:
        raise NotFoundError("Role")
    # Recheck current caller authority after any wait on this authorized row.
    # This does not serialize independent capability/membership writers.
    try:
        await _require_mutation_capability(db, granted_by, "perm.manage", team_id)
    except (ForbiddenError, NotFoundError):
        raise NotFoundError("Role") from None
    result = await db.execute(
        select(UserRole).where(
            UserRole.user_id == user_id, UserRole.role_id == role_id,
            UserRole.team_id == team_id,
        )
    )
    ur = result.scalar_one_or_none()
    if not ur:
        raise NotFoundError("UserRole", f"{user_id}/{role_id}")
    await db.delete(ur)
    await db.flush()


async def check_permission(db: AsyncSession, user_id: str, permission_code: str,
                           team_id: str | None = None) -> bool:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user and user.is_superadmin:
        return True

    stmt = (
        # Multiple valid role grants still represent one boolean capability.
        select(Permission.code).distinct()  # covers: BAS-022
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, Permission.code == permission_code)
    )
    if team_id:
        stmt = stmt.where(or_(UserRole.team_id == team_id, UserRole.team_id.is_(None)))
    elif permission_code.startswith("sys."):
        # A system permission asked for without a team needs a global grant:
        # a sys.* role held inside one team must not act across the platform.
        stmt = stmt.where(UserRole.team_id.is_(None))

    result = await db.execute(stmt)
    return result.scalar_one_or_none() is not None


async def get_user_permissions(db: AsyncSession, user_id: str,
                               team_id: str | None = None) -> dict:
    role_stmt = select(Role.name).join(UserRole).where(UserRole.user_id == user_id)
    if team_id:
        role_stmt = role_stmt.where(or_(UserRole.team_id == team_id, UserRole.team_id.is_(None)))

    result = await db.execute(role_stmt)
    roles = list(result.scalars().all())

    perm_stmt = (
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id)
    )
    if team_id:
        perm_stmt = perm_stmt.where(or_(UserRole.team_id == team_id, UserRole.team_id.is_(None)))

    result = await db.execute(perm_stmt)
    permissions = list(set(result.scalars().all()))

    return {"user_id": user_id, "team_id": team_id, "roles": roles, "permissions": permissions}


async def list_permissions(db: AsyncSession, category: str | None = None,
                           app_id: str | None = None,
                           page: int = 1, per_page: int = 100) -> dict:
    stmt = select(Permission)
    count_stmt = select(func.count(Permission.id))

    if category:
        stmt = stmt.where(Permission.category == category)
        count_stmt = count_stmt.where(Permission.category == category)
    if app_id:
        stmt = stmt.where(Permission.app_id == app_id)
        count_stmt = count_stmt.where(Permission.app_id == app_id)

    total_result = await db.execute(count_stmt)
    total = total_result.scalar()

    result = await db.execute(stmt.offset((page - 1) * per_page).limit(per_page))
    perms = result.scalars().all()

    return {
        "items": [{"id": p.id, "code": p.code, "description": p.description,
                    "category": p.category} for p in perms],
        "total": total, "page": page, "per_page": per_page,
    }


async def ensure_permission(db: AsyncSession, code: str, description: str,
                            category: str, app_id: str | None = None) -> Permission:
    result = await db.execute(select(Permission).where(Permission.code == code))
    perm = result.scalar_one_or_none()
    if not perm:
        perm = Permission(code=code, description=description, category=category, app_id=app_id)
        db.add(perm)
        await db.flush()
    return perm
