"""Real isolated DB/ASGI proof for role mutation capability and team boundaries.

Authentication is overridden with synthetic principals; this does not establish
JWT authentication, deployed middleware, concurrency or production parity.
"""
import ast
import json
import re
from pathlib import Path
import uuid

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base, get_db
from middleware.auth import get_current_user, require_user
from models.permission import Permission, Role, RolePermission, UserRole
from models.audit import AuditLog
from models.team import Team, TeamMember
from models.user import User
from routers.permissions import router
from routers.delegated_admin import router as delegated_router
from routers.execute import router as execute_router
from app.routers.execute import router as retained_execute_router
from commands.registry import registry
import commands.definitions  # noqa: F401 -- register the real command handlers
from utils.errors import ForbiddenError
import services.permission as permission_service


# covers: BAS-022
@pytest.fixture
async def role_boundary():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as db:
            users = {}
            for name in ["manager", "member", "other", "superadmin"]:
                user = User(email=f"{name}@role-boundary.invalid", username=name,
                            password_hash="synthetic-not-a-credential", is_active=True,
                            is_superadmin=name == "superadmin")
                db.add(user)
                users[name] = user
            await db.flush()
            teams = {}
            for name in ["a", "b"]:
                team = Team(name=name, slug=f"boundary-{name}", owner_id=users["superadmin"].id)
                db.add(team)
                teams[name] = team
            await db.flush()
            for name in ["manager", "member"]:
                db.add(TeamMember(team_id=teams["a"].id, user_id=users[name].id))
            db.add(TeamMember(team_id=teams["b"].id, user_id=users["other"].id))
            manager_role = Role(name="team-a-manager", team_id=teams["a"].id)
            db.add(manager_role)
            await db.flush()
            for code in ["role.manage", "perm.manage"]:
                permission = Permission(code=code, category="system")
                db.add(permission)
                await db.flush()
                db.add(RolePermission(role_id=manager_role.id, permission_id=permission.id))
            db.add(UserRole(user_id=users["manager"].id, role_id=manager_role.id,
                            team_id=teams["a"].id))
            targets = {}
            for scope in ["a", "b", "global"]:
                team_id = teams[scope].id if scope != "global" else None
                role = Role(name=f"target-{scope}", description="original", team_id=team_id)
                db.add(role)
                await db.flush()
                target = users["other"] if scope == "b" else users["member"]
                assignment = UserRole(user_id=target.id, role_id=role.id, team_id=team_id)
                db.add(assignment)
                targets[scope] = (role, assignment, target)
            await db.flush()
            await db.commit()
            current = {"user": users["member"]}
            app = FastAPI()
            app.include_router(router, prefix="/api")
            app.include_router(delegated_router, prefix="/api")
            app.include_router(execute_router, prefix="/api/v1")
            app.include_router(retained_execute_router, prefix="/retained/v1")

            # covers: BAS-022
            async def override_db():
                # Mirror production's commit-after-return behavior: a refusal
                # envelope must not leave a partial write to be committed.
                try:
                    yield db
                    await db.commit()
                except Exception:
                    await db.rollback()
                    raise

            # covers: BAS-022
            async def override_user():
                return current["user"]

            app.dependency_overrides[get_db] = override_db
            app.dependency_overrides[require_user] = override_user
            app.dependency_overrides[get_current_user] = override_user
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://synthetic") as client:
                yield db, client, current, users, teams, targets
    finally:
        await engine.dispose()


# covers: BAS-022
async def mutate(client, operation, role, target, team_id):
    if operation == "create":
        return await client.post("/api/permissions/roles", json={
            "name": "attempted-new-role", "team_id": team_id, "permission_codes": []})
    if operation == "update":
        return await client.patch(f"/api/permissions/roles/{role.id}", json={
            "role_id": role.id, "name": "attempted-rename", "permission_codes": []})
    if operation == "delete":
        return await client.delete(f"/api/permissions/roles/{role.id}")
    body = {"user_id": target.id, "role_id": role.id, "team_id": team_id}
    return await client.post(f"/api/permissions/{operation}", json=body)


# covers: BAS-022
async def database_state(db):
    roles = (await db.execute(select(Role.id, Role.name, Role.description, Role.team_id))).all()
    grants = (await db.execute(select(UserRole.id, UserRole.user_id, UserRole.role_id,
                                    UserRole.team_id))).all()
    codes = (await db.execute(select(RolePermission.role_id, RolePermission.permission_id))).all()
    return tuple(sorted(tuple(row) for row in roles)), tuple(sorted(tuple(row) for row in grants)), tuple(sorted(tuple(row) for row in codes))


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("boundary", ["no-capability", "other-team", "global"])
async def test_mutations_refuse_without_target_scope_capability_and_keep_rows(role_boundary, operation, boundary):
    db, client, current, users, teams, targets = role_boundary
    scope = "a" if boundary == "no-capability" else "b" if boundary == "other-team" else "global"
    current["user"] = users["member"] if boundary == "no-capability" else users["manager"]
    role, assignment, target = targets[scope]
    # ASSIGN needs an unassigned target, so lack of capability cannot be hidden
    # by an existing-assignment conflict.
    if operation == "assign":
        await db.delete(assignment)
        await db.commit()
    before = await database_state(db)
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200, "Existing client envelope status must stay stable"
    body = response.json()
    assert body["ok"] is False, "Unprivileged or out-of-team mutation succeeded"
    assert body["error"]["code"] in {"FORBIDDEN", "NOT_FOUND"}, body
    assert await database_state(db) == before, "Refused envelope committed a partial mutation"


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("principal,scope", [("manager", "a"), ("superadmin", "global")])
async def test_mutations_allow_authorized_in_scope_principal(role_boundary, operation, principal, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users[principal]
    role, assignment, target = targets[scope]
    if operation == "assign":
        await db.delete(assignment)
        await db.commit()
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200
    assert response.json()["ok"] is True, response.json()
    if operation == "create":
        created = (await db.execute(select(Role).where(Role.name == "attempted-new-role"))).scalar_one()
        assert created.team_id == role.team_id
    elif operation == "update":
        assert (await db.get(Role, role.id)).name == "attempted-rename"
    elif operation == "delete":
        assert await db.get(Role, role.id) is None
    else:
        present = (await db.execute(select(UserRole.id).where(
            UserRole.user_id == target.id, UserRole.role_id == role.id,
            UserRole.team_id == role.team_id))).scalar_one_or_none()
        assert (present is not None) == (operation == "assign")


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("caller_kind", ["missing", "string"])
async def test_mutation_service_rejects_trusted_caller_bypass(role_boundary, operation, caller_kind):
    db, client, current, users, teams, targets = role_boundary
    role, assignment, target = targets["a"]
    caller = None if caller_kind == "missing" else users["superadmin"].id
    before = await database_state(db)
    with pytest.raises(ForbiddenError):
        if operation == "create":
            await permission_service.create_role(db, name="untrusted", team_id=role.team_id,
                                                 granted_by=caller)
        elif operation == "update":
            await permission_service.update_role(db, role.id, name="untrusted", granted_by=caller)
        elif operation == "delete":
            await permission_service.delete_role(db, role.id, granted_by=caller)
        elif operation == "assign":
            await permission_service.assign_role(db, target.id, role.id, team_id=role.team_id,
                                                 granted_by=caller)
        else:
            await permission_service.remove_role(db, target.id, role.id, team_id=role.team_id,
                                                 granted_by=caller)
    await db.commit()
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
async def test_inactive_caller_cannot_mutate_even_when_auth_dependency_is_bypassed(role_boundary, operation):
    db, client, current, users, teams, targets = role_boundary
    manager = users["manager"]
    current["user"] = manager
    manager.is_active = False
    await db.commit()
    role, assignment, target = targets["a"]
    before = await database_state(db)
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert await database_state(db) == before


# covers: BAS-022
async def test_scoped_manager_cannot_bake_other_team_capability_into_role(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    b_role = targets["b"][0]
    code = Permission(code="synthetic.resource.read", category="synthetic")
    db.add(code)
    await db.flush()
    db.add(RolePermission(role_id=b_role.id, permission_id=code.id))
    db.add(UserRole(user_id=users["manager"].id, role_id=b_role.id, team_id=teams["b"].id))
    await db.commit()
    before = await database_state(db)
    response = await client.post("/api/permissions/roles", json={
        "name": "cross-scope-grant", "team_id": teams["a"].id,
        "permission_codes": [code.code]})
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("mismatch", ["role-scope", "target-membership"])
async def test_superadmin_assignment_still_requires_consistent_role_and_member_scope(role_boundary, mismatch):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["superadmin"]
    role = targets["a"][0]
    team_id = teams["b"].id if mismatch == "role-scope" else teams["a"].id
    before = await database_state(db)
    response = await client.post("/api/permissions/assign", json={
        "role_id": role.id, "user_id": users["other"].id, "team_id": team_id})
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("operation", ["update", "delete"])
@pytest.mark.parametrize("principal,scope", [("member", "a"), ("manager", "b")])
async def test_unavailable_role_probes_have_identical_envelopes_without_requesting_row_locks(
    role_boundary, operation, principal, scope,
):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users[principal]
    role = targets[scope][0]
    before = await database_state(db)
    locking_selects = []

    # Observe actual ORM requests, not PostgreSQL lock execution: SQLite ignores
    # FOR UPDATE. A separate real PostgreSQL check is still required.
    # covers: BAS-022
    def observe_statement(state):
        if getattr(state.statement, "_for_update_arg", None) is not None:
            locking_selects.append(state.statement)

    event.listen(db.sync_session, "do_orm_execute", observe_statement)
    try:
        # covers: BAS-022
        async def request(role_id):
            if operation == "update":
                return await client.patch(f"/api/permissions/roles/{role_id}", json={
                    "role_id": role_id, "name": "unavailable-probe"})
            return await client.delete(f"/api/permissions/roles/{role_id}")

        existing = await request(role.id)
        absent = await request(str(uuid.uuid4()))
    finally:
        event.remove(db.sync_session, "do_orm_execute", observe_statement)
    assert existing.status_code == absent.status_code == 200
    assert existing.json() == absent.json(), "Refusal disclosed whether the role exists or its scope"
    assert existing.json()["ok"] is False
    assert existing.json()["error"]["code"] == "NOT_FOUND"
    assert locking_selects == [], "Unauthorized request issued a row-locking SELECT"
    assert await database_state(db) == before


# covers: BAS-022
async def test_assignment_hides_nonmember_and_absent_user_identically(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    role = targets["a"][0]
    before = await database_state(db)
    body = {"role_id": role.id, "team_id": teams["a"].id}
    foreign = await client.post("/api/permissions/assign", json={**body, "user_id": users["other"].id})
    absent = await client.post("/api/permissions/assign", json={**body, "user_id": str(uuid.uuid4())})
    assert foreign.status_code == absent.status_code == 200
    assert foreign.json() == absent.json(), "Assignment refusal disclosed cross-team user existence"
    assert foreign.json()["error"]["code"] == "NOT_FOUND"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("kind", ["missing", "string", "inactive", "nonmember"])
async def test_caller_can_grant_is_false_for_unavailable_callers(role_boundary, kind):
    db, client, current, users, teams, targets = role_boundary
    caller = users["manager"]
    team_id = teams["a"].id
    if kind == "missing":
        caller = None
    elif kind == "string":
        caller = caller.id
    elif kind == "inactive":
        caller.is_active = False
        await db.commit()
    else:
        team_id = teams["b"].id
    assert await permission_service.caller_can_grant(
        db, caller, "role.manage", team_id=team_id,
    ) is False


# covers: BAS-022
def test_retained_and_root_mutation_guards_have_matching_function_asts():
    source_root = Path(__file__).resolve().parents[2]
    functions = []
    module_guards = []
    for relative in ["services/permission.py", "app/services/permission.py"]:
        tree = ast.parse((source_root / relative).read_text(encoding="utf-8-sig"))
        module_guards.append([ast.dump(node, include_attributes=False) for node in tree.body
                              if isinstance(node, (ast.Import, ast.ImportFrom)) or
                              (isinstance(node, ast.Assign) and any(
                                  isinstance(target, ast.Name) and target.id == "SYS_ADMIN_CODE"
                                  for target in node.targets))])
        functions.append({node.name: ast.dump(node, include_attributes=False)
                          for node in tree.body
                          if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))})
    names = {"_active_caller", "_require_team_membership", "_scope_codes",
             "_require_mutation_capability", "caller_can_grant", "_ensure_can_grant_codes",
             "_role_for_mutation", "_role_permission_codes", "create_role", "update_role",
             "delete_role", "assign_role", "remove_role"}
    assert module_guards[0] == module_guards[1], "Retained guard imports/constants diverged"
    assert names <= functions[0].keys() and names <= functions[1].keys()
    for name in names:
        assert functions[0][name] == functions[1][name], f"Retained mutation guard diverged: {name}"


# covers: BAS-022
async def add_fixture_code(db, role, code="synthetic.resource.read"):
    permission = (await db.execute(select(Permission).where(Permission.code == code))).scalar_one_or_none()
    if permission is None:
        permission = Permission(code=code, category="synthetic")
        db.add(permission)
        await db.flush()
    if await db.get(RolePermission, (role.id, permission.id)) is None:
        db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        await db.flush()
    return permission


# covers: BAS-022
async def fixture_manager_role(db):
    return (await db.execute(select(Role).where(Role.name == "team-a-manager"))).scalar_one()


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "assign"])
@pytest.mark.parametrize("code_source", ["missing", "other-team", "sys-admin"])
async def test_all_grant_paths_reject_codes_not_grantable_in_target_scope(role_boundary, operation, code_source):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    target_role, assignment, target = targets["a"]
    holder_role = await fixture_manager_role(db) if code_source == "sys-admin" else targets["b"][0]
    code = await add_fixture_code(db, holder_role,
                                  "sys.admin" if code_source == "sys-admin" else "synthetic.resource.read")
    if code_source == "other-team":
        db.add(UserRole(user_id=users["manager"].id, role_id=holder_role.id, team_id=teams["b"].id))
    if operation == "assign":
        await add_fixture_code(db, target_role, code.code)
        await db.delete(assignment)
    await db.commit()
    before = await database_state(db)
    if operation == "create":
        response = await client.post("/api/permissions/roles", json={
            "name": "refused-code", "team_id": teams["a"].id, "permission_codes": [code.code]})
    elif operation == "update":
        response = await client.patch(f"/api/permissions/roles/{target_role.id}", json={
            "role_id": target_role.id, "permission_codes": [code.code]})
    else:
        response = await mutate(client, operation, target_role, target, teams["a"].id)
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("entry", ["rest", "execute"])
async def test_assignment_hides_foreign_and_absent_roles_identically(role_boundary, entry):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    before = await database_state(db)
    replies = []
    # The real execute refusal rolls back and expires fixture ORM instances.
    # Pin request identifiers before dispatch, just as a real client would.
    target_user_id, team_id = users["member"].id, teams["a"].id
    role_ids = (targets["b"][0].id, str(uuid.uuid4()))
    for role_id in role_ids:
        if entry == "execute":
            # Synthetic auth returns the same session object; real auth reloads
            # the principal for each request, including after handler rollback.
            await db.refresh(current["user"])
        body = {"user_id": target_user_id, "role_id": role_id, "team_id": team_id}
        response = await (client.post("/api/permissions/assign", json=body) if entry == "rest"
                          else client.post("/api/v1/execute", json={
                              "command": "PERM.ASSIGN_ROLE", "params": body}))
        assert response.status_code == 200
        replies.append(response.json())
    assert replies[0] == replies[1], "Assignment refusal disclosed foreign role existence"
    assert replies[0]["ok"] is False and replies[0]["error"]["code"] == "NOT_FOUND"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("scope", ["a", "b", "global"])
async def test_remove_authorizes_role_scope_before_locking(role_boundary, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    role, assignment, target = targets[scope]
    if scope == "global":
        # Shared global definitions are valid in an explicit team assignment.
        assignment.team_id = teams["a"].id
        await db.commit()
    before = await database_state(db)
    locking_selects = []

    # covers: BAS-022
    def observe_statement(state):
        if getattr(state.statement, "_for_update_arg", None) is not None:
            locking_selects.append(state.statement)

    event.listen(db.sync_session, "do_orm_execute", observe_statement)
    try:
        response = await client.post("/api/permissions/remove", json={
            "user_id": target.id, "role_id": role.id, "team_id": teams["a"].id})
        if scope == "b":
            absent = await client.post("/api/permissions/remove", json={
                "user_id": target.id, "role_id": str(uuid.uuid4()), "team_id": teams["a"].id})
            assert response.status_code == absent.status_code == 200
            assert response.json() == absent.json()
    finally:
        event.remove(db.sync_session, "do_orm_execute", observe_statement)
    assert response.status_code == 200
    if scope != "b":
        assert response.json()["ok"] is True
        assert len(locking_selects) == 1
        assert await db.get(UserRole, assignment.id) is None
    else:
        assert response.json()["ok"] is False
        assert response.json()["error"]["code"] == "NOT_FOUND"
        assert locking_selects == [], "Foreign or unavailable role caused a locking SELECT"
        assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("scope", ["a", "b", "global"])
async def test_shared_role_definition_assigned_in_team_stays_in_that_team(role_boundary, operation, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    manager_role = await fixture_manager_role(db)
    manager_role.team_id = None  # Keep its UserRole assignment explicitly in A.
    db.add(TeamMember(team_id=teams["b"].id, user_id=users["manager"].id))
    role, assignment, target = targets[scope]
    if operation == "assign":
        await db.delete(assignment)
    await db.commit()
    before = await database_state(db)
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200
    if scope == "a":
        assert response.json()["ok"] is True, response.json()
        assert await database_state(db) != before
    else:
        assert response.json()["ok"] is False
        assert response.json()["error"]["code"] in {"FORBIDDEN", "NOT_FOUND"}
        assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("scope", ["a", "b", "global"])
async def test_shared_role_code_is_grantable_only_in_its_assignment_team(role_boundary, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    manager_role = await fixture_manager_role(db)
    manager_role.team_id = None
    code = await add_fixture_code(db, manager_role)
    db.add(TeamMember(team_id=teams["b"].id, user_id=users["manager"].id))
    await db.commit()
    before = await database_state(db)
    response = await client.post("/api/permissions/roles", json={
        "name": "shared-team-code", "team_id": targets[scope][0].team_id,
        "permission_codes": [code.code]})
    assert response.status_code == 200
    if scope == "a":
        assert response.json()["ok"] is True
        assert await db.get(RolePermission, (response.json()["data"]["id"], code.id)) is not None
    else:
        assert response.json()["ok"] is False
        assert await database_state(db) == before


# covers: BAS-022
async def test_execute_integrity_error_keeps_actor_audit_and_rolls_back_mutation(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    actor_id = users["manager"].id
    role_id = targets["a"][0].id
    duplicate_name = (await fixture_manager_role(db)).name
    before = await database_state(db)
    response = await client.post("/api/v1/execute", json={
        "command": "ROLE.UPDATE", "params": {"role_id": role_id, "name": duplicate_name}})
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is False and body["error"]["code"] == "INTERNAL_ERROR"
    assert body["error"]["message"] == "An internal error occurred"
    assert duplicate_name not in response.text and "IntegrityError" not in response.text
    assert await database_state(db) == before
    rows = (await db.execute(select(AuditLog.user_id, AuditLog.result).where(
        AuditLog.command == "ROLE.UPDATE"))).all()
    assert rows == [(actor_id, "error")]


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "assign"])
async def test_all_grant_paths_allow_real_codes_held_in_target_scope(role_boundary, operation):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    role, assignment, target = targets["a"]
    code = await add_fixture_code(db, await fixture_manager_role(db))
    if operation == "assign":
        await add_fixture_code(db, role, code.code)
        await db.delete(assignment)
    await db.commit()
    if operation == "create":
        response = await client.post("/api/permissions/roles", json={
            "name": "allowed-code", "team_id": teams["a"].id, "permission_codes": [code.code]})
        assert response.status_code == 200 and response.json()["ok"] is True
        role_id = response.json()["data"]["id"]
    elif operation == "update":
        role_id = role.id
        response = await client.patch(f"/api/permissions/roles/{role_id}", json={
            "role_id": role_id, "permission_codes": [code.code]})
    else:
        role_id = role.id
        response = await mutate(client, operation, role, target, teams["a"].id)
    assert response.status_code == 200 and response.json()["ok"] is True
    assert await db.get(RolePermission, (role_id, code.id)) is not None
    if operation == "assign":
        assert (await db.execute(select(UserRole.id).where(
            UserRole.user_id == target.id, UserRole.role_id == role_id,
            UserRole.team_id == teams["a"].id))).scalar_one_or_none() is not None


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
async def test_membership_alone_does_not_transfer_another_teams_capability(role_boundary, operation):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    db.add(TeamMember(team_id=teams["b"].id, user_id=users["manager"].id))
    role, assignment, target = targets["b"]
    if operation == "assign":
        await db.delete(assignment)
    await db.commit()
    before = await database_state(db)
    response = await mutate(client, operation, role, target, teams["b"].id)
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"]["code"] in {"FORBIDDEN", "NOT_FOUND"}
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("scope", ["a", "global"])
async def test_team_role_misassigned_globally_does_not_authorize_mutations(role_boundary, operation, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    manager_role = await fixture_manager_role(db)
    grant = (await db.execute(select(UserRole).where(
        UserRole.user_id == users["manager"].id, UserRole.role_id == manager_role.id))).scalar_one()
    grant.team_id = None
    role, assignment, target = targets[scope]
    if operation == "assign":
        await db.delete(assignment)
    await db.commit()
    before = await database_state(db)
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"]["code"] in {"FORBIDDEN", "NOT_FOUND"}
    assert await database_state(db) == before


# covers: BAS-022
async def make_fixture_platform_grant(db, user):
    role = await fixture_manager_role(db)
    role.team_id = None
    grant = (await db.execute(select(UserRole).where(
        UserRole.user_id == user.id, UserRole.role_id == role.id))).scalar_one()
    grant.team_id = None
    await db.commit()
    return role


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("scope", ["a", "b"])
async def test_explicit_platform_grants_still_require_target_membership(role_boundary, operation, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    await make_fixture_platform_grant(db, users["manager"])
    role, assignment, target = targets[scope]
    if operation == "assign":
        await db.delete(assignment)
        await db.commit()
    before = await database_state(db)
    response = await mutate(client, operation, role, target, role.team_id)
    assert response.status_code == 200
    if scope == "a":
        assert response.json()["ok"] is True, response.json()
        assert await database_state(db) != before
    else:
        assert response.json()["ok"] is False
        assert response.json()["error"]["code"] == "NOT_FOUND"
        assert await database_state(db) == before


# covers: BAS-022
async def test_explicit_platform_code_can_be_granted_only_inside_membership_scope(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    platform_role = await make_fixture_platform_grant(db, users["manager"])
    code = await add_fixture_code(db, platform_role)
    await db.commit()
    response = await client.post("/api/permissions/roles", json={
        "name": "explicit-platform-code", "team_id": teams["a"].id,
        "permission_codes": [code.code]})
    assert response.status_code == 200 and response.json()["ok"] is True
    role_id = response.json()["data"]["id"]
    assert await db.get(RolePermission, (role_id, code.id)) is not None


# covers: BAS-022
async def test_superadmin_cannot_assign_team_role_at_global_scope(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["superadmin"]
    before = await database_state(db)
    response = await client.post("/api/permissions/assign", json={
        "user_id": users["member"].id, "role_id": targets["a"][0].id, "team_id": None})
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert await database_state(db) == before


# covers: BAS-022
async def test_removal_refuses_inconsistent_assignment_scope(role_boundary):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["superadmin"]
    role = targets["a"][0]
    db.add(UserRole(user_id=users["other"].id, role_id=role.id, team_id=teams["b"].id))
    await db.commit()
    before = await database_state(db)
    response = await client.post("/api/permissions/remove", json={
        "user_id": users["other"].id, "role_id": role.id, "team_id": teams["b"].id})
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("entry", ["patch", "delete", "delegated-delete"])
async def test_system_role_invariant_covers_normal_and_delegated_routes(role_boundary, entry):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["superadmin"]
    role = targets["a"][0]
    role.is_system = True
    await db.commit()
    before = await database_state(db)
    if entry == "patch":
        response = await client.patch(f"/api/permissions/roles/{role.id}", json={
            "role_id": role.id, "name": "forbidden-system-edit"})
    else:
        path = "/api/delegated-admin/roles/" if entry == "delegated-delete" else "/api/permissions/roles/"
        response = await client.delete(path + role.id)
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert await database_state(db) == before
    assert (await db.get(Role, role.id)).is_system is True


# covers: BAS-022
async def execute_mutation(client, operation, role, target, team_id):
    if operation == "create":
        command, params = "ROLE.CREATE", {"name": "command-created", "team_id": team_id,
                                           "permission_codes": []}
    elif operation == "update":
        command, params = "ROLE.UPDATE", {"role_id": role.id, "name": "command-updated"}
    elif operation == "delete":
        command, params = "ROLE.DELETE", {"role_id": role.id}
    else:
        command = "PERM.ASSIGN_ROLE" if operation == "assign" else "PERM.REMOVE_ROLE"
        params = {"user_id": target.id, "role_id": role.id, "team_id": team_id}
    return await client.post("/api/v1/execute", json={"command": command, "params": params})


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("scope", ["a", "b"])
async def test_real_command_entry_uses_same_target_scope_guard(role_boundary, operation, scope):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    actor_id = users["manager"].id
    role, assignment, target = targets[scope]
    if operation == "assign":
        await db.delete(assignment)
        await db.commit()
    before = await database_state(db)
    response = await execute_mutation(client, operation, role, target, role.team_id)
    assert response.status_code == 200
    if scope == "a":
        assert response.json()["ok"] is True, response.json()
        assert await database_state(db) != before
    else:
        assert response.json()["ok"] is False
        assert response.json()["error"]["code"] in {"FORBIDDEN", "NOT_FOUND"}
        assert await database_state(db) == before
    command = {"create": "ROLE.CREATE", "update": "ROLE.UPDATE", "delete": "ROLE.DELETE",
               "assign": "PERM.ASSIGN_ROLE", "remove": "PERM.REMOVE_ROLE"}[operation]
    audit_rows = (await db.execute(select(AuditLog.user_id, AuditLog.result).where(
        AuditLog.command == command, AuditLog.user_id == actor_id))).all()
    assert audit_rows == [(actor_id, "success" if scope == "a" else "error")]


# covers: BAS-022
@pytest.mark.parametrize("operation", ["create", "update", "delete", "assign", "remove"])
@pytest.mark.parametrize("entry", ["rest", "execute"])
async def test_inactive_platform_superadmin_cannot_mutate_through_either_entry(role_boundary, operation, entry):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["superadmin"]
    users["superadmin"].is_active = False
    await db.commit()
    role, assignment, target = targets["a"]
    before = await database_state(db)
    response = await (mutate(client, operation, role, target, role.team_id) if entry == "rest"
                      else execute_mutation(client, operation, role, target, role.team_id))
    assert response.status_code == 200 and response.json()["ok"] is False
    # Keep the existing distinct refusal codes of the two public entry points.
    assert response.json()["error"]["code"] == ("FORBIDDEN" if entry == "rest" else "AUTH_ERROR")
    assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("prefix", ["/api/v1", "/retained/v1"])
@pytest.mark.parametrize("failure_kind", ["runtime", "integrity", "database"])
@pytest.mark.parametrize("request_context", ["bare", "middleware"])
async def test_generic_command_failure_is_private_bounded_and_rolls_back(
    role_boundary, monkeypatch, caplog, prefix, failure_kind, request_context,
):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    actor_id, role_id = users["manager"].id, targets["a"][0].id
    before = await database_state(db)
    sensitive = "synthetic-private-failure-payload-" * 100
    assert len(sensitive) > AuditLog.__table__.c.error_message.type.length
    if request_context == "middleware":
        from middleware.security_audit import SecurityAuditMiddleware
        declarations = []

        # Real correlation middleware, with unrelated durable security-event
        # persistence explicitly replaced by an in-memory synthetic observer.
        # covers: BAS-022
        async def observe_security_event(kind, **kwargs):
            declarations.append((kind, kwargs))

        monkeypatch.setattr("middleware.security_audit.record_event", observe_security_event)
        client._transport.app.add_middleware(SecurityAuditMiddleware)

    # Fault injection after a real flushed mutation, through the actual router
    # transaction/error path. It is not physical PostgreSQL overflow evidence.
    # covers: BAS-022
    async def failing_handler(db, user, **params):
        role = await db.get(Role, role_id)
        role.description = "must-roll-back"
        await db.flush()
        if failure_kind == "integrity":
            raise IntegrityError("synthetic SQL", {"private": sensitive}, RuntimeError(sensitive))
        if failure_kind == "database":
            raise SQLAlchemyError(sensitive)
        raise RuntimeError(sensitive)

    monkeypatch.setattr(registry.get("ROLE.UPDATE"), "handler", failing_handler)
    response = await client.post(prefix + "/execute", json={
        "command": "ROLE.UPDATE", "params": {"role_id": role_id, "name": "unused"}})
    assert response.status_code == 200
    assert response.json()["error"] == {
        "code": "INTERNAL_ERROR", "message": "An internal error occurred"}
    assert response.json()["ok"] is False
    assert await database_state(db) == before
    entries = (await db.execute(select(AuditLog).where(AuditLog.command == "ROLE.UPDATE"))).scalars().all()
    assert len(entries) == 1
    entry = entries[0]
    assert (entry.user_id, entry.result) == (actor_id, "error")
    reference = entry.error_message.rsplit(" ", 1)[-1]
    if request_context == "middleware":
        assert str(uuid.UUID(reference)) == reference
        assert response.headers["x-security-request-id"] == reference
        assert sum(kind == "api.refusal.reported" for kind, _ in declarations) == 1
    else:
        assert re.fullmatch(r"Internal command failure; reference [0-9a-f]{32}", entry.error_message)
    assert len(entry.error_message) <= AuditLog.__table__.c.error_message.type.length
    assert "synthetic-private" not in entry.error_message
    records = [record for record in caplog.records if record.name == "bastion.execute"]
    assert len(records) == 1
    assert records[0].exc_info is None
    assert "synthetic-private" not in records[0].getMessage()
    assert reference in records[0].getMessage()
    diagnostic = json.loads(records[0].getMessage())
    assert diagnostic["reference"] == reference
    assert diagnostic["error_code"] == "INTERNAL_ERROR"
    assert diagnostic["category"] == {
        "runtime": "unexpected", "integrity": "database_integrity", "database": "database"}[failure_kind]
    assert diagnostic["exception_type"] == {
        "runtime": "builtins.RuntimeError", "integrity": "sqlalchemy.exc.IntegrityError",
        "database": "sqlalchemy.exc.SQLAlchemyError"}[failure_kind]


# covers: BAS-022
@pytest.mark.parametrize("operation", ["update", "delete", "remove"])
@pytest.mark.parametrize("entry", ["rest", "execute"])
@pytest.mark.parametrize("authority", ["retained", "revoked-after-lock"])
async def test_postlock_authority_is_rechecked_and_refusal_keeps_resources(
    role_boundary, monkeypatch, operation, entry, authority,
):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    role, assignment, target = targets["a"]
    original = permission_service._require_mutation_capability
    calls = []

    # Controlled source-intent interleaving; SQLite does not execute PG locks.
    # covers: BAS-022
    async def require_current_authority(db, caller, code, team_id):
        calls.append((code, team_id))
        if len(calls) == 2 and authority == "revoked-after-lock":
            raise ForbiddenError("Synthetic authority revoked while waiting")
        return await original(db, caller, code, team_id)

    monkeypatch.setattr(permission_service, "_require_mutation_capability", require_current_authority)
    before = await database_state(db)
    response = await (mutate(client, operation, role, target, role.team_id) if entry == "rest"
                      else execute_mutation(client, operation, role, target, role.team_id))
    assert response.status_code == 200
    assert len(calls) == 2, "Mutation skipped or duplicated its pre/post-lock authority checks"
    if authority == "retained":
        assert response.json()["ok"] is True, response.json()
        assert await database_state(db) != before
    else:
        assert response.json()["ok"] is False
        assert response.json()["error"] == {"code": "NOT_FOUND", "message": "Role not found"}
        assert await database_state(db) == before


# covers: BAS-022
@pytest.mark.parametrize("operation", ["update", "delete", "remove"])
@pytest.mark.parametrize("entry", ["rest", "execute"])
async def test_lock_query_remains_pinned_to_observed_role_scope(role_boundary, operation, entry):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    role, assignment, target = targets["a"]
    role_id, target_team_id, foreign_team_id = role.id, teams["a"].id, teams["b"].id
    # Give the caller both capabilities in B too: without the scope predicate,
    # the post-lock authorization alone would permit the moved resource.
    db.add(TeamMember(team_id=foreign_team_id, user_id=users["manager"].id))
    other_holder = targets["b"][0]
    for code in ("role.manage", "perm.manage"):
        await add_fixture_code(db, other_holder, code)
    db.add(UserRole(user_id=users["manager"].id, role_id=other_holder.id, team_id=foreign_team_id))
    await db.commit()
    before = await database_state(db)
    moves = []

    # This intentionally moves a real row inside the same synthetic transaction
    # immediately before the actual locking statement; it proves the predicate,
    # not an independent committed writer or physical PostgreSQL isolation.
    # covers: BAS-022
    def move_before_lock(state):
        if getattr(state.statement, "_for_update_arg", None) is not None:
            assert not moves
            state.session.execute(update(Role).where(Role.id == role_id).values(team_id=foreign_team_id))
            moves.append(role_id)

    event.listen(db.sync_session, "do_orm_execute", move_before_lock)
    try:
        response = await (mutate(client, operation, role, target, target_team_id) if entry == "rest"
                          else execute_mutation(client, operation, role, target, target_team_id))
    finally:
        event.remove(db.sync_session, "do_orm_execute", move_before_lock)
    assert response.status_code == 200
    assert response.json()["ok"] is False
    assert response.json()["error"] == {"code": "NOT_FOUND", "message": "Role not found"}
    assert moves == [role_id]
    # REST commits the deliberately injected move; execute rolls back the same
    # synthetic transaction on refusal. Neither entry may mutate role contents
    # or assignments. This difference is not claimed as real writer behavior.
    expected_roles = tuple(sorted(
        (rid, name, description, foreign_team_id if entry == "rest" and rid == role_id else team_id)
        for rid, name, description, team_id in before[0]))
    assert await database_state(db) == (expected_roles, before[1], before[2])


# covers: BAS-022
@pytest.mark.parametrize("prefix", ["/api/v1", "/retained/v1"])
async def test_domain_failure_rolls_back_partial_mutation_and_keeps_actor_audit(
    role_boundary, monkeypatch, prefix,
):
    db, client, current, users, teams, targets = role_boundary
    current["user"] = users["manager"]
    actor_id, role_id = users["manager"].id, targets["a"][0].id
    before = await database_state(db)

    # covers: BAS-022
    async def refusing_handler(db, user, **params):
        role = await db.get(Role, role_id)
        role.description = "domain-refusal-must-roll-back"
        await db.flush()
        raise ForbiddenError("Synthetic expected refusal")

    monkeypatch.setattr(registry.get("ROLE.UPDATE"), "handler", refusing_handler)
    response = await client.post(prefix + "/execute", json={
        "command": "ROLE.UPDATE", "params": {"role_id": role_id, "name": "unused"}})
    assert response.status_code == 200 and response.json()["ok"] is False
    assert response.json()["error"] == {"code": "FORBIDDEN", "message": "Synthetic expected refusal"}
    assert await database_state(db) == before
    rows = (await db.execute(select(AuditLog.user_id, AuditLog.result, AuditLog.error_message).where(
        AuditLog.command == "ROLE.UPDATE"))).all()
    assert rows == [(actor_id, "error", "Synthetic expected refusal")]


# covers: BAS-022
@pytest.mark.parametrize("service_copy", ["root", "retained"])
@pytest.mark.parametrize("scope", ["global-query", "a", "b"])
async def test_overlapping_role_grants_do_not_break_permission_boolean(role_boundary, service_copy, scope):
    db, client, current, users, teams, targets = role_boundary
    # Real multiple role joins: a user may receive the same code in two teams.
    # This checks the existing boolean query contract, not canonical deny-wins.
    caller_id = users["manager"].id
    other_holder = targets["b"][0]
    await add_fixture_code(db, other_holder, "role.manage")
    db.add(TeamMember(team_id=teams["b"].id, user_id=caller_id))
    db.add(UserRole(user_id=caller_id, role_id=other_holder.id, team_id=teams["b"].id))
    await db.commit()
    before = await database_state(db)
    from app.services import permission as retained_permission_service
    service = permission_service if service_copy == "root" else retained_permission_service
    team_id = None if scope == "global-query" else teams[scope].id
    assert await service.check_permission(db, caller_id, "role.manage", team_id=team_id) is True
    assert await service.check_permission(db, caller_id, "synthetic.absent", team_id=team_id) is False
    assert await database_state(db) == before
