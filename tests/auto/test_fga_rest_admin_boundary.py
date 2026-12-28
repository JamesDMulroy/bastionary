"""The /fga REST routes follow the same rule as the FGA.* commands.

Any signed-in user may check their own access; checking someone else's,
like every other graph operation, is for a global admin. Only an admin (sys.admin or
superadmin) may write, delete, read the graph or expand an object, so one
customer cannot read or rewrite another's permissions.

Authentication is overridden with synthetic principals.
"""
import commands.definitions  # noqa: F401 -- register the real command handlers
import models  # noqa: F401
import pytest
from commands.registry import registry
from database import Base, get_db
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from middleware.auth import get_current_user
from models.user import User
from routers.fga import router
from routers.fga_review import router as review_router
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

TUPLE = {"object_type": "doc", "object_id": "readme", "relation": "viewer",
             "subject_type": "user", "subject_id": "al"}
ADMIN_ONLY = [
    ("post", "/fga/write", TUPLE),
    ("post", "/fga/delete", TUPLE),
    ("post", "/fga/read", {}),
    ("get", "/fga/expand", None),
    ("post", "/fga/sweep-expired", None),
    ("get", "/fga/changes", None),
    ("get", "/fga/decisions", None),
    ("get", "/fga/decisions/export", None),
    ("post", "/fga/model/analyze", {}),
    ("post", "/fga/model/diff", {"dsl": "model\n  schema 1.1\ntype user\n"}),
    ("post", "/fga/model/impact", {"dsl": "model\n  schema 1.1\ntype user\n"}),
]


@pytest.fixture
async def client_for():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db:
        users = {}
        for name in ("plain", "root", "teamadmin"):
            users[name] = User(email=f"{name}@fga-boundary.invalid", username=name,
                               password_hash="synthetic-not-a-credential", is_active=True,
                               is_superadmin=name == "root")
            db.add(users[name])
        await db.flush()
        await _grant_sys_admin_in_team(db, users["teamadmin"])
        await db.commit()

    clients = []

    def make(name):
        app = FastAPI()
        app.include_router(router)
        app.include_router(review_router)

        async def _db():
            async with factory() as session:
                yield session

        app.dependency_overrides[get_db] = _db
        app.dependency_overrides[get_current_user] = lambda: users[name]
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    make.users = users
    yield make
    for client in clients:
        await client.aclose()
    await engine.dispose()


async def _call(client, method, path, body):
    if method == "get":
        return await client.get(path, params={k: TUPLE[k] for k in ("object_type", "object_id", "relation")})
    return await client.post(path, json=body)


@pytest.mark.parametrize("method,path,body", ADMIN_ONLY)
async def test_plain_user_is_refused(client_for, method, path, body):
    response = await _call(client_for("plain"), method, path, body)
    assert response.status_code == 403


@pytest.mark.parametrize("method,path,body", ADMIN_ONLY)
async def test_admin_is_allowed(client_for, method, path, body):
    response = await _call(client_for("root"), method, path, body)
    assert response.status_code == 200


async def _grant_sys_admin_in_team(db, user):
    from models.permission import Permission, Role, RolePermission, UserRole
    from models.team import Team
    team = Team(name="Team A", slug="team-a", owner_id=user.id)
    perm = Permission(code="sys.admin", category="system")
    role = Role(name="team-sysadmin", team_id=team.id)
    db.add(team)
    await db.flush()
    role.team_id = team.id
    db.add_all([perm, role])
    await db.flush()
    db.add_all([RolePermission(role_id=role.id, permission_id=perm.id),
                UserRole(user_id=user.id, role_id=role.id, team_id=team.id)])
    await db.flush()


async def test_plain_user_may_check_themselves(client_for):
    me = str(client_for.users["plain"].id)
    response = await client_for("plain").post("/fga/check", json=TUPLE | {"subject_id": me})
    assert response.status_code == 200
    assert response.json()["data"]["allowed"] is False


async def test_check_of_another_subject_needs_admin(client_for):
    assert (await client_for("plain").post("/fga/check", json=TUPLE)).status_code == 403
    assert (await client_for("root").post("/fga/check", json=TUPLE)).status_code == 200


@pytest.mark.parametrize("method,path,body", ADMIN_ONLY)
async def test_team_scoped_sys_admin_is_not_global(client_for, method, path, body):
    response = await _call(client_for("teamadmin"), method, path, body)
    assert response.status_code == 403


def test_commands_carry_the_same_rule():
    assert registry.get("FGA.CHECK").permissions == []
    for code in ("FGA.WRITE", "FGA.DELETE", "FGA.READ", "FGA.EXPAND", "FGA.EXPLAIN",
                 "FGA.SWEEP_EXPIRED", "FGA.CHANGES"):
        assert registry.get(code).permissions == ["sys.admin"]


async def test_check_command_refuses_another_subject(client_for):
    from utils.errors import ForbiddenError
    handler = registry.get("FGA.CHECK").handler
    plain = client_for.users["plain"]
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        async with async_sessionmaker(engine)() as db:
            with pytest.raises(ForbiddenError):
                await handler(db, plain, **TUPLE, namespace="default")
            mine = await handler(db, plain, **(TUPLE | {"subject_id": str(plain.id)}), namespace="default")
            assert mine["allowed"] is False
    finally:
        await engine.dispose()
