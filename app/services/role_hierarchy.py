"""Role hierarchy — inherited permissions through parent-child role relationships.

A role inherits all permissions from its parent, grandparent, etc.
Example: "team_admin" -> "team_member" -> "viewer"
  - team_admin gets all team_member + viewer permissions plus its own.

This implements the [MISSING] "Role hierarchy / inheritance" feature.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.permission import Role, RolePermission, Permission


async def set_parent_role(db: AsyncSession, role_id: str, parent_role_id: str | None) -> dict:
    """Set a role's parent. Pass None to remove parent."""
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise ValueError(f"Role {role_id} not found")

    if parent_role_id:
        # Prevent circular references
        parent_result = await db.execute(select(Role).where(Role.id == parent_role_id))
        parent = parent_result.scalar_one_or_none()
        if not parent:
            raise ValueError(f"Parent role {parent_role_id} not found")

        # Walk up ancestry to check for cycles
        ancestors = await _get_ancestors(db, parent_role_id)
        if role_id in ancestors:
            raise ValueError("Circular role hierarchy detected")

    role.parent_role_id = parent_role_id
    await db.flush()
    await db.refresh(role)

    return {
        "role_id": role.id,
        "role_name": role.name,
        "parent_role_id": role.parent_role_id,
    }


async def get_role_hierarchy(db: AsyncSession, role_id: str) -> dict:
    """Get the full hierarchy for a role (ancestors + descendants)."""
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise ValueError(f"Role {role_id} not found")

    ancestors = await _get_ancestor_roles(db, role_id)
    descendants = await _get_descendant_roles(db, role_id)

    return {
        "role": _role_to_dict(role),
        "ancestors": [_role_to_dict(r) for r in ancestors],
        "descendants": [_role_to_dict(r) for r in descendants],
        "depth": len(ancestors),
    }


async def get_effective_permissions(db: AsyncSession, role_id: str) -> list[dict]:
    """Get all permissions for a role, including inherited from ancestors.

    This is the key function — it collects permissions from the role itself
    and all its ancestors up the hierarchy chain.
    """
    role_ids = [role_id]
    ancestors = await _get_ancestors(db, role_id)
    role_ids.extend(ancestors)

    # Get all permissions for these roles
    result = await db.execute(
        select(Permission)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .where(RolePermission.role_id.in_(role_ids))
        .distinct()
    )
    permissions = result.scalars().all()

    return [
        {
            "id": p.id,
            "code": p.code,
            "description": p.description,
            "category": p.category,
        }
        for p in permissions
    ]


async def get_full_tree(db: AsyncSession) -> list[dict]:
    """Get the full role tree (all root roles with nested children)."""
    result = await db.execute(
        select(Role).where(Role.parent_role_id == None).order_by(Role.name)
    )
    roots = result.scalars().all()
    return [await _build_tree_node(db, r) for r in roots]


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _get_ancestors(db: AsyncSession, role_id: str, max_depth: int = 20) -> list[str]:
    """Walk up the parent chain. Returns list of ancestor role IDs."""
    ancestors = []
    current_id = role_id
    visited = set()

    for _ in range(max_depth):
        result = await db.execute(select(Role).where(Role.id == current_id))
        role = result.scalar_one_or_none()
        if not role or not role.parent_role_id:
            break
        if role.parent_role_id in visited:
            break  # cycle protection
        visited.add(role.parent_role_id)
        ancestors.append(role.parent_role_id)
        current_id = role.parent_role_id

    return ancestors


async def _get_ancestor_roles(db: AsyncSession, role_id: str) -> list[Role]:
    """Get ancestor Role objects."""
    ids = await _get_ancestors(db, role_id)
    if not ids:
        return []
    result = await db.execute(select(Role).where(Role.id.in_(ids)))
    return list(result.scalars().all())


async def _get_descendant_roles(db: AsyncSession, role_id: str) -> list[Role]:
    """Get all descendant Role objects (BFS).

    Perf (NXT-37): query the entire BFS frontier per level with a single
    ``parent_role_id IN (...)`` instead of one query per node (was N+1 in the
    number of descendants). Same descendant set; only the query count drops to
    one-per-level.
    """
    descendants = []
    visited = {role_id}
    frontier = [role_id]

    while frontier:
        result = await db.execute(
            select(Role).where(Role.parent_role_id.in_(frontier))
        )
        children = result.scalars().all()
        next_frontier = []
        for child in children:
            if child.id not in visited:
                visited.add(child.id)
                descendants.append(child)
                next_frontier.append(child.id)
        frontier = next_frontier

    return descendants


async def _build_tree_node(db: AsyncSession, role: Role) -> dict:
    """Recursively build a tree node for a role."""
    result = await db.execute(
        select(Role).where(Role.parent_role_id == role.id).order_by(Role.name)
    )
    children = result.scalars().all()

    node = _role_to_dict(role)
    node["children"] = [await _build_tree_node(db, c) for c in children]
    return node


def _role_to_dict(role: Role) -> dict:
    return {
        "id": role.id,
        "name": role.name,
        "description": role.description,
        "team_id": role.team_id,
        "is_system": role.is_system,
        "parent_role_id": role.parent_role_id,
        "created_at": role.created_at.isoformat() if role.created_at else None,
    }
