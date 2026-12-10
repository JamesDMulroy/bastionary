import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from database import Base
from database import get_db
from models.app import App, AppInstall
import models.permission  # noqa: F401
from middleware.auth import get_current_user
from models.service import ServiceRegistration
from models.team import Team, TeamMember
from models.user import User
from routers import execute
from commands.definitions import (
    install_add,
    install_list,
    install_remove,
    install_update_config,
    member_list,
    team_get,
    user_get,
    user_export_data_handler,
    user_metadata_get,
    user_metadata_set,
)
import services.user_metadata as metadata_svc
from utils.errors import ForbiddenError, NotFoundError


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
    member = TeamMember(team_id=team.id, user_id=user.id, role=role)
    session.add(member)
    await session.flush()
    return member


async def create_app(session, prefix):
    app = App(name=f"{prefix} App", slug=f"{prefix}-app", description="test", redirect_urls=[])
    session.add(app)
    await session.flush()
    return app


async def create_install(session, app, team, installed_by):
    install = AppInstall(
        app_id=app.id,
        team_id=team.id,
        installed_by=installed_by.id,
        config={},
    )
    session.add(install)
    await session.flush()
    return install


async def test_user_get_blocks_other_user_but_allows_self_and_superadmin(db_session):
    caller = await create_user(db_session, "user-get-caller")
    target = await create_user(db_session, "user-get-target")
    admin = await create_user(db_session, "user-get-admin", is_superadmin=True)

    with pytest.raises(ForbiddenError) as exc:
        await user_get(db_session, caller, user_id=target.id)
    assert exc.value.status == 403

    assert (await user_get(db_session, caller, user_id=caller.id))["id"] == caller.id
    assert (await user_get(db_session, admin, user_id=target.id))["id"] == target.id


async def test_user_set_metadata_blocks_other_user_but_allows_self_and_superadmin(db_session):
    caller = await create_user(db_session, "metadata-set-caller")
    target = await create_user(db_session, "metadata-set-target")
    admin = await create_user(db_session, "metadata-set-admin", is_superadmin=True)

    with pytest.raises(ForbiddenError) as exc:
        await user_metadata_set(db_session, caller, user_id=target.id, key="color", value="red")
    assert exc.value.status == 403

    own = await user_metadata_set(db_session, caller, user_id=caller.id, key="color", value="blue")
    admin_result = await user_metadata_set(db_session, admin, user_id=target.id, key="color", value="green")
    assert own["user_metadata"]["color"] == "blue"
    assert admin_result["user_metadata"]["color"] == "green"


async def test_user_get_metadata_blocks_other_user_but_allows_self_and_superadmin(db_session):
    caller = await create_user(db_session, "metadata-get-caller")
    target = await create_user(db_session, "metadata-get-target")
    admin = await create_user(db_session, "metadata-get-admin", is_superadmin=True)
    await metadata_svc.merge_user_metadata(db_session, caller.id, {"level": "self"})
    await metadata_svc.merge_user_metadata(db_session, target.id, {"level": "target"})

    with pytest.raises(ForbiddenError) as exc:
        await user_metadata_get(db_session, caller, user_id=target.id)
    assert exc.value.status == 403

    own = await user_metadata_get(db_session, caller, user_id=caller.id)
    admin_result = await user_metadata_get(db_session, admin, user_id=target.id)
    assert own["user_metadata"]["level"] == "self"
    assert admin_result["user_metadata"]["level"] == "target"


async def test_user_export_data_blocks_other_user_but_allows_self_and_superadmin(db_session):
    caller = await create_user(db_session, "export-caller")
    target = await create_user(db_session, "export-target")
    admin = await create_user(db_session, "export-admin", is_superadmin=True)

    with pytest.raises(ForbiddenError) as exc:
        await user_export_data_handler(
            db_session,
            caller,
            user_id=target.id,
            include_audit=False,
            include_sessions=False,
        )
    assert exc.value.status == 403

    own = await user_export_data_handler(db_session, caller, include_audit=False, include_sessions=False)
    admin_result = await user_export_data_handler(
        db_session,
        admin,
        user_id=target.id,
        include_audit=False,
        include_sessions=False,
    )
    assert own["user"]["id"] == caller.id
    assert admin_result["user"]["id"] == target.id


async def test_install_remove_blocks_non_member_but_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "remove-owner")
    member = await create_user(db_session, "remove-member")
    outsider = await create_user(db_session, "remove-outsider")
    admin = await create_user(db_session, "remove-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "remove")
    await add_member(db_session, team, member)
    app = await create_app(db_session, "remove")
    await create_install(db_session, app, team, owner)

    with pytest.raises(ForbiddenError) as exc:
        await install_remove(db_session, outsider, app_id=app.id, team_id=team.id)
    assert exc.value.status == 403

    assert await install_remove(db_session, member, app_id=app.id, team_id=team.id) == {"removed": True}
    await create_install(db_session, app, team, owner)
    assert await install_remove(db_session, admin, app_id=app.id, team_id=team.id) == {"removed": True}


async def test_install_update_config_blocks_non_member_but_allows_member_and_superadmin(db_session):
    # covers: BAS-022 BAS-031
    owner = await create_user(db_session, "config-owner")
    member = await create_user(db_session, "config-member")
    outsider = await create_user(db_session, "config-outsider")
    admin = await create_user(db_session, "config-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "config")
    await add_member(db_session, team, member)
    app = await create_app(db_session, "config")
    await create_install(db_session, app, team, owner)

    with pytest.raises(ForbiddenError) as exc:
        await install_update_config(db_session, outsider, app_id=app.id, team_id=team.id, config={"a": 1})
    assert exc.value.status == 403

    member_result = await install_update_config(db_session, member, app_id=app.id, team_id=team.id, config={"a": 2})
    assert member_result["config"] == {"a": 2}
    admin_result = await install_update_config(db_session, admin, app_id=app.id, team_id=team.id, config={"a": 3})
    assert admin_result["config"] == {"a": 3}


async def test_install_list_blocks_non_member_but_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "list-owner")
    member = await create_user(db_session, "list-member")
    outsider = await create_user(db_session, "list-outsider")
    admin = await create_user(db_session, "list-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "list")
    await add_member(db_session, team, member)
    app = await create_app(db_session, "list")
    await create_install(db_session, app, team, owner)

    with pytest.raises(ForbiddenError) as exc:
        await install_list(db_session, outsider, team_id=team.id)
    assert exc.value.status == 403

    assert len(await install_list(db_session, member, team_id=team.id)) == 1
    assert len(await install_list(db_session, admin, team_id=team.id)) == 1


async def test_install_add_blocks_non_member_but_allows_member_and_superadmin(db_session):
    # covers: BAS-022 BAS-031
    owner = await create_user(db_session, "add-owner")
    member = await create_user(db_session, "add-member")
    outsider = await create_user(db_session, "add-outsider")
    admin = await create_user(db_session, "add-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "add")
    await add_member(db_session, team, member)
    blocked_app = await create_app(db_session, "add-blocked")
    member_app = await create_app(db_session, "add-member")
    admin_app = await create_app(db_session, "add-admin")

    with pytest.raises(ForbiddenError) as exc:
        await install_add(db_session, outsider, app_id=blocked_app.id, team_id=team.id, config={})
    assert exc.value.status == 403

    member_result = await install_add(db_session, member, app_id=member_app.id, team_id=team.id, config={})
    admin_result = await install_add(db_session, admin, app_id=admin_app.id, team_id=team.id, config={})
    assert member_result["team_id"] == team.id
    assert admin_result["team_id"] == team.id


async def test_member_list_blocks_non_member_but_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "members-owner")
    member = await create_user(db_session, "members-member")
    outsider = await create_user(db_session, "members-outsider")
    admin = await create_user(db_session, "members-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "members")
    await add_member(db_session, team, member)

    with pytest.raises(ForbiddenError) as exc:
        await member_list(db_session, outsider, team_id=team.id)
    assert exc.value.status == 403

    assert (await member_list(db_session, member, team_id=team.id))["total"] >= 1
    assert (await member_list(db_session, admin, team_id=team.id))["total"] >= 1


async def test_team_get_blocks_non_member_but_allows_member_and_superadmin(db_session):
    owner = await create_user(db_session, "team-get-owner")
    member = await create_user(db_session, "team-get-member")
    outsider = await create_user(db_session, "team-get-outsider")
    admin = await create_user(db_session, "team-get-admin", is_superadmin=True)
    team = await create_team(db_session, owner, "team-get")
    await add_member(db_session, team, member)

    # covers: BAS-022 BAS-031
    # The production contract conceals an existing foreign team's existence.
    missing_team_id = "00000000-0000-0000-0000-000000000000"  # synthetic absent fixture
    with pytest.raises(NotFoundError) as exc:
        await team_get(db_session, outsider, team_id=team.id)
    with pytest.raises(NotFoundError) as missing:
        await team_get(db_session, outsider, team_id=missing_team_id)
    assert exc.value.status == missing.value.status == 404
    assert exc.value.code == missing.value.code == "NOT_FOUND"
    assert exc.value.message.replace(team.id, "<id>") == missing.value.message.replace(missing_team_id, "<id>")
    assert "TeamMember" not in exc.value.message
    assert str(outsider.id) not in exc.value.message

    assert (await team_get(db_session, member, team_id=team.id))["id"] == team.id
    assert (await team_get(db_session, admin, team_id=team.id))["id"] == team.id


async def test_service_logs_requires_sys_admin_permission(db_session):
    caller = await create_user(db_session, "logs-caller")
    admin = await create_user(db_session, "logs-admin", is_superadmin=True)
    db_session.add(ServiceRegistration(name="logs-service"))
    await db_session.flush()

    app = FastAPI()
    app.include_router(execute.router)
    current = {"user": caller}

    async def override_db():
        yield db_session

    async def override_user():
        return current["user"]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        blocked = await client.post(
            "/execute",
            json={"command": "SERVICE.LOGS", "params": {"name": "logs-service", "lines": 1}},
        )
        current["user"] = admin
        allowed = await client.post(
            "/execute",
            json={"command": "SERVICE.LOGS", "params": {"name": "logs-service", "lines": 1}},
        )

    assert blocked.json()["error"]["code"] == "FORBIDDEN"
    assert allowed.json()["ok"] is True
