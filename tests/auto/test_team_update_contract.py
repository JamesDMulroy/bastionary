"""Regression coverage for the REST team update service contract."""

from types import SimpleNamespace

import pytest

from routers import teams
from schemas.team import TeamUpdateParams


@pytest.mark.asyncio
@pytest.mark.parametrize("body_team_id", ["synthetic-path-team", "synthetic-body-team"])
async def test_update_team_forwards_only_update_fields(body_team_id, monkeypatch):
    # covers: BAS-022
    db = object()
    user = SimpleNamespace(id="synthetic-authenticated-user")
    team = SimpleNamespace(id="synthetic-path-team", name="Updated team")
    calls = []

    async def update(db_arg, team_id, user_id, **kwargs):
        calls.append((db_arg, team_id, user_id, kwargs))
        return team

    monkeypatch.setattr(teams.team_svc, "update_team", update)

    response = await teams.update_team(
        team_id="synthetic-path-team",
        body=TeamUpdateParams(
            team_id=body_team_id,
            name="Updated team",
            description=None,
            settings={"theme": "dark"},
        ),
        user=user,
        db=db,
    )

    assert calls == [(
        db,
        "synthetic-path-team",
        "synthetic-authenticated-user",
        {"name": "Updated team", "settings": {"theme": "dark"}},
    )]
    assert response["ok"] is True
    assert response["data"] == {"id": "synthetic-path-team", "name": "Updated team"}
