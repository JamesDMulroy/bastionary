import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from database import Base, get_db
from middleware.auth import require_user
from models.app import App, AppInstall
from models.organization import Organization
from models.team import Team, TeamMember
from models.user import User
from routers import apps as apps_router
from routers import nested_orgs as nested_orgs_router
from routers import teams as teams_router


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


async def create_user(session, prefix, is_superadmin=False):
    user = User(
        email=f"{prefix}@example.com",
        username=prefix,
        password_hash="hash",
        is_active=True,
        is_superadmin=is_superadmin,
    )
    session.add(user)
    await session.flush()
    return user


async def create_team(session, owner, prefix):
    team = Team(name=f"{prefix} Team", slug=f"{prefix}-team", owner_id=owner.id)
    session.add(team)
    await session.flush()
    session.add(TeamMember(team_id=team.id, user_id=owner.id, role="owner"))
    await session.flush()
    return team


async def add_member(session, team, user, role="member"):
    session.add(TeamMember(team_id=team.id, user_id=user.id, role=role))
    await session.flush()


async def create_app_install(session, team, owner, prefix):
    app = App(name=f"{prefix} App", slug=f"{prefix}-app", description="test", redirect_urls=[])
    session.add(app)
    await session.flush()
    install = AppInstall(app_id=app.id, team_id=team.id, installed_by=owner.id, config={})
    session.add(install)
    await session.flush()
    return app, install


def build_client(session, current):
    app = FastAPI()
    app.include_router(teams_router.router, prefix="/api")
    app.include_router(apps_router.router, prefix="/api")
    app.include_router(nested_orgs_router.router, prefix="/api")

    async def override_db():
        yield session

    async def override_user():
        return current["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_user] = override_user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_rest_team_members_blocks_non_member_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "rest-members-owner")
    member = await create_user(db_session, "rest-members-member")
    outsider = await create_user(db_session, "rest-members-outsider")
    admin = await create_user(db_session, "rest-members-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "rest-members")
    await add_member(db_session, team, member)
    current = {"user": outsider}

    async with build_client(db_session, current) as client:
        blocked = await client.get(f"/api/teams/{team.id}/members")
        current["user"] = member
        allowed_member = await client.get(f"/api/teams/{team.id}/members")
        current["user"] = admin
        allowed_admin = await client.get(f"/api/teams/{team.id}/members")

    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "FORBIDDEN"
    assert allowed_member.status_code == 200
    assert allowed_member.json()["data"]["total"] >= 1
    assert allowed_admin.status_code == 200


async def test_rest_app_installs_block_non_member_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "rest-installs-owner")
    member = await create_user(db_session, "rest-installs-member")
    outsider = await create_user(db_session, "rest-installs-outsider")
    admin = await create_user(db_session, "rest-installs-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "rest-installs")
    await add_member(db_session, team, member)
    app, _install = await create_app_install(db_session, team, owner, "rest-installs")
    current = {"user": outsider}

    async with build_client(db_session, current) as client:
        blocked_list = await client.get(f"/api/installs/{team.id}")
        blocked_patch = await client.patch(
            f"/api/installs/{app.id}/{team.id}/config",
            json={"app_id": app.id, "team_id": team.id, "config": {"mode": "blocked"}},
        )
        current["user"] = member
        allowed_member = await client.get(f"/api/installs/{team.id}")
        current["user"] = admin
        allowed_admin = await client.patch(
            f"/api/installs/{app.id}/{team.id}/config",
            json={"app_id": app.id, "team_id": team.id, "config": {"mode": "admin"}},
        )

    assert blocked_list.status_code == 403
    assert blocked_patch.status_code == 403
    assert allowed_member.status_code == 200
    assert len(allowed_member.json()["data"]) == 1
    assert allowed_admin.status_code == 200
    assert allowed_admin.json()["data"]["config"] == {"mode": "admin"}


async def test_nested_orgs_hide_cross_owner_reads_and_scope_lists(db_session):
    owner = await create_user(db_session, "nested-org-owner")
    other_owner = await create_user(db_session, "nested-org-other")
    admin = await create_user(db_session, "nested-org-admin", is_superadmin=True)
    owner_org = Organization(name="Owner Org", slug="owner-org", owner_id=owner.id)
    other_org = Organization(name="Other Org", slug="other-org", owner_id=other_owner.id)
    db_session.add_all([owner_org, other_org])
    await db_session.flush()
    owner_child = Organization(name="Owner Child", slug="owner-child", owner_id=owner.id, parent_id=owner_org.id)
    other_child = Organization(name="Other Child", slug="other-child", owner_id=other_owner.id, parent_id=other_org.id)
    db_session.add_all([owner_child, other_child])
    await db_session.flush()
    current = {"user": owner}

    async with build_client(db_session, current) as client:
        hidden_get = await client.get(f"/api/organizations/{other_org.id}")
        hidden_hierarchy = await client.get(f"/api/organizations/{other_org.id}/hierarchy")
        hidden_children = await client.get("/api/organizations/list", params={"parent_id": other_org.id})
        scoped_list = await client.get("/api/organizations/list")
        current["user"] = admin
        admin_get = await client.get(f"/api/organizations/{other_org.id}")
        admin_list = await client.get("/api/organizations/list")

    assert hidden_get.status_code == 404
    assert hidden_hierarchy.status_code == 404
    assert hidden_children.status_code == 404
    assert scoped_list.status_code == 200
    assert {o["id"] for o in scoped_list.json()["data"]["organizations"]} == {owner_org.id}
    assert admin_get.status_code == 200
    assert {o["id"] for o in admin_list.json()["data"]["organizations"]} == {owner_org.id, other_org.id}
