import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from database import Base, get_db
from middleware.auth import require_user
from models.entity import Entity
from models.organization import Organization
from models.team import Team, TeamMember
from models.user import User
from routers import entities as entities_router
from routers import organizations as organizations_router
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


def build_client(session, current):
    app = FastAPI()
    app.include_router(teams_router.router, prefix="/api")
    app.include_router(organizations_router.router, prefix="/api")
    app.include_router(entities_router.router, prefix="/api")

    async def override_db():
        yield session

    async def override_user():
        return current["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_user] = override_user
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_cross_tenant_team_read_blocked_member_and_superadmin_allowed(db_session):
    owner = await create_user(db_session, "tenant-team-owner")
    outsider = await create_user(db_session, "tenant-team-outsider")
    admin = await create_user(db_session, "tenant-team-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "tenant-team")
    current = {"user": outsider}

    async with build_client(db_session, current) as client:
        blocked = await client.get(f"/api/teams/{team.id}")
        missing = await client.get("/api/teams/00000000-0000-0000-0000-000000000000")
        current["user"] = owner
        owner_ok = await client.get(f"/api/teams/{team.id}")
        current["user"] = admin
        admin_ok = await client.get(f"/api/teams/{team.id}")

    # covers: BAS-022
    # Preserve the production 404 contract and strengthen existence-oracle coverage.
    assert blocked.status_code == missing.status_code == 404
    assert "TeamMember" not in blocked.text
    assert str(outsider.id) not in blocked.text
    assert owner_ok.status_code == 200
    assert admin_ok.status_code == 200


async def test_org_read_write_activity_owner_only_with_superadmin_bypass(db_session):
    owner = await create_user(db_session, "tenant-org-owner")
    outsider = await create_user(db_session, "tenant-org-outsider")
    admin = await create_user(db_session, "tenant-org-admin", is_superadmin=True)
    org = Organization(name="Tenant Org", slug="tenant-org", owner_id=owner.id)
    db_session.add(org)
    await db_session.flush()
    current = {"user": outsider}

    async with build_client(db_session, current) as client:
        blocked_get = await client.get(f"/api/organizations/{org.id}")
        blocked_put = await client.put(f"/api/organizations/{org.id}", json={"name": "Blocked"})
        blocked_activity = await client.post(f"/api/organizations/{org.id}/activity", json={"event": "blocked"})
        current["user"] = owner
        owner_get = await client.get(f"/api/organizations/{org.id}")
        owner_put = await client.put(f"/api/organizations/{org.id}", json={"name": "Owner OK"})
        current["user"] = admin
        admin_get = await client.get(f"/api/organizations/{org.id}")

    assert blocked_get.status_code == 404
    assert blocked_put.status_code == 404
    assert blocked_activity.status_code == 404
    assert owner_get.status_code == 200
    assert owner_put.status_code == 200
    assert admin_get.status_code == 200


async def test_entity_access_is_creator_scoped_with_superadmin_bypass(db_session):
    creator = await create_user(db_session, "tenant-entity-creator")
    outsider = await create_user(db_session, "tenant-entity-outsider")
    admin = await create_user(db_session, "tenant-entity-admin", is_superadmin=True)
    owned = Entity(tenant_id="alpha", entity_type="service", name="owned", data={}, created_by=creator.id)
    foreign = Entity(tenant_id="alpha", entity_type="service", name="foreign", data={}, created_by=outsider.id)
    db_session.add_all([owned, foreign])
    await db_session.flush()
    current = {"user": outsider}

    async with build_client(db_session, current) as client:
        blocked_get = await client.get(f"/api/entities/{owned.id}")
        blocked_patch = await client.patch(f"/api/entities/{owned.id}", json={"name": "blocked"})
        outsider_list = await client.get("/api/entities", params={"tenant_id": "alpha"})
        current["user"] = creator
        creator_get = await client.get(f"/api/entities/{owned.id}")
        creator_patch = await client.patch(f"/api/entities/{owned.id}", json={"name": "creator ok"})
        creator_list = await client.get("/api/entities", params={"tenant_id": "alpha"})
        current["user"] = admin
        admin_get = await client.get(f"/api/entities/{foreign.id}")

    assert blocked_get.status_code == 404
    assert blocked_patch.status_code == 404
    assert outsider_list.status_code == 200
    assert [e["id"] for e in outsider_list.json()["data"]["entities"]] == [foreign.id]
    assert creator_get.status_code == 200
    assert creator_patch.status_code == 200
    assert [e["id"] for e in creator_list.json()["data"]["entities"]] == [owned.id]
    assert admin_get.status_code == 200
