import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import models  # noqa: F401
from database import Base
import services.tenant_isolation as isolation_svc


@pytest.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as session:
        yield session
    await engine.dispose()


async def test_tenant_isolation_self_test_runs_real_denied_probes(db_session):
    result = await isolation_svc.run_isolation_test(db_session)

    assert result["passed"] is True
    assert result["tests_run"] >= 4
    assert result["failures"] == []
    assert len(result["probes"]) == result["tests_run"]
    assert all(probe["passed"] is True for probe in result["probes"])
    assert all(probe["status"] in {403, 404} for probe in result["probes"])


async def test_tenant_isolation_raw_get_team_is_classified_internal(db_session):
    result = await isolation_svc.run_isolation_test(db_session)
    internal = {path["name"]: path for path in result["internal_paths"]}

    assert "team.get_team.raw" in internal
    assert internal["team.get_team.raw"]["classification"] == "internal"
    assert internal["team.get_team.raw"]["accessible"] is True
    assert "team.get_team.raw" not in {probe["name"] for probe in result["probes"]}


async def test_tenant_isolation_detects_removed_guard(db_session, monkeypatch):
    original_get_team = isolation_svc.team_svc.get_team

    async def ungated_get_team(db, team_id, requester=None, **kwargs):
        return await original_get_team(db, team_id)

    monkeypatch.setattr(isolation_svc.team_svc, "get_team", ungated_get_team)
    result = await isolation_svc.run_isolation_test(db_session)

    assert result["passed"] is False
    assert any("team.get_team" in failure for failure in result["failures"])
