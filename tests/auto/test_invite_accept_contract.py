"""Regression coverage for the team invite acceptance service contract."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from routers import teams
from schemas.team import AcceptInviteParams


@pytest.mark.asyncio
async def test_accept_invite_uses_service_dictionary_contract(monkeypatch):
    # covers: TEAM-INVITE-ACCEPT
    db = object()
    user = SimpleNamespace(id="synthetic-user")
    result = {"team_id": "synthetic-team", "role": "member", "member_id": "synthetic-member"}
    accept_invite = AsyncMock(return_value=result)
    monkeypatch.setattr(teams.team_svc, "accept_invite", accept_invite)

    success = await teams.accept_invite(
        AcceptInviteParams(token="synthetic-invite-token"), user=user, db=db
    )

    accept_invite.assert_awaited_once_with(db, "synthetic-invite-token", user.id)
    assert success["ok"] is True
    assert success["data"] == {
        "team_id": "synthetic-team", "user_id": "synthetic-user", "role": "member",
    }
