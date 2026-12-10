# -*- coding: utf-8 -*-

import pytest
from tests.integration.utils import assert_status_code, get_random_token
from app.models import TeamMember, Team
from app.commands.invite.accept import AcceptInvite

def test_invite_success():
    # Arrange
    member = TeamMember.create(name="Alice", email="alice@example.com")
    member.save()
    team = Team.create(name="My Team", description="My Team")
    team.save()

    # Act
    result = AcceptInvite("My Team", get_random_token(member))

    # Assert
    assert result == "OK"

def test_invite_invalid_team():
    # Arrange
    member = TeamMember.create(name="Alice", email="alice@example.com")
    member.save()

    # Act
    result = AcceptInvite("Invalid Team", get_random_token(member))

    # Assert
    assert result == "TEAM_NOT_FOUND"
