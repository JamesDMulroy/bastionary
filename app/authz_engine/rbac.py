"""Classic RBAC expressed as relationship tuples — one engine, three models.

RBAC needs no second evaluator. Roles, role hierarchy, and permission grants are
modeled with a reserved ``role`` object type and resolved on the ReBAC path:

  - assign a role:      tuple(role:<name>, assignee, user:<id>)
  - role inheritance:   tuple(role:<child>, assignee, role:<parent>#assignee)
                        (every assignee of <parent> is also an assignee of
                        <child>, i.e. <parent> inherits <child>'s permissions)
  - grant permission:   tuple(<resource>, <permission>, role:<name>#assignee)

A resource type that participates in RBAC declares its permission relations as
accepting ``role#assignee`` usersets — :func:`rbac_role_type` and
:func:`grant_permission` keep the model consistent.
"""

from __future__ import annotations

from .engine import AuthorizationEngine
from .model import AuthorizationModel, This, TypeModel

ROLE_TYPE = "role"
ASSIGNEE = "assignee"


def ensure_role_type(model: AuthorizationModel) -> None:
    """Add/repair the reserved ``role`` type so assignees may be users or roles."""
    if ROLE_TYPE not in model.types:
        model.types[ROLE_TYPE] = TypeModel(name=ROLE_TYPE)
    if "user" not in model.types:
        model.types["user"] = TypeModel(name="user")
    role = model.types[ROLE_TYPE]
    role.relations[ASSIGNEE] = This(("user", f"{ROLE_TYPE}#{ASSIGNEE}"))


async def assign_role(
    engine: AuthorizationEngine, *, user: str, role: str, namespace: str = "default"
) -> bool:
    """Give ``user`` (a ``type:id`` ref) the named role."""
    return await engine.write_tuple(
        object=f"{ROLE_TYPE}:{role}", relation=ASSIGNEE, subject=user, namespace=namespace
    )


async def revoke_role(
    engine: AuthorizationEngine, *, user: str, role: str, namespace: str = "default"
) -> bool:
    return await engine.delete_tuple(
        object=f"{ROLE_TYPE}:{role}", relation=ASSIGNEE, subject=user, namespace=namespace
    )


async def add_inheritance(
    engine: AuthorizationEngine, *, parent: str, child: str, namespace: str = "default"
) -> bool:
    """``parent`` inherits ``child``'s permissions (parent ⊇ child)."""
    return await engine.write_tuple(
        object=f"{ROLE_TYPE}:{child}",
        relation=ASSIGNEE,
        subject=f"{ROLE_TYPE}:{parent}#{ASSIGNEE}",
        namespace=namespace,
    )


async def grant_permission(
    engine: AuthorizationEngine,
    *,
    resource: str,
    permission: str,
    role: str,
    namespace: str = "default",
) -> bool:
    """Bind ``role`` to a ``permission`` relation on ``resource`` (a type:id ref)."""
    return await engine.write_tuple(
        object=resource,
        relation=permission,
        subject=f"{ROLE_TYPE}:{role}#{ASSIGNEE}",
        namespace=namespace,
    )


async def has_role(
    engine: AuthorizationEngine, *, user: str, role: str, namespace: str = "default"
) -> bool:
    """True if ``user`` holds ``role`` directly or via inheritance."""
    decision = await engine.check(
        subject=user, action=ASSIGNEE, resource=f"{ROLE_TYPE}:{role}", namespace=namespace
    )
    return decision.allowed
