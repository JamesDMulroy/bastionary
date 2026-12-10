# -*- coding: utf-8 -*-

import pytest
import json
from app import teams

def test_teams_create():
    team = teams.create('test-team')
    assert team['name'] == 'test-team'
    assert team['id'] == 'test-team'

def test_teams_invite():
    team = teams.create('test-team')
    user = teams.invite('test-user', team['id'])
    assert user in teams.get_members(team['id'])
    assert teams.get_member_role(team['id'], 'test-user') == 'admin'

def test_teams_invite_denied():
    team = teams.create('test-team')
    with pytest.raises(teams.TooManyInvitesError):
        teams.invite('test-user', team['id'], 3)

def test_teams_invite_already_member():
    team = teams.create('test-team')
    teams.invite('test-user', team['id'])
    with pytest.raises(teams.AlreadyAMemberError):
        teams.invite('test-user', team['id'])

def test_teams_role_not_found():
    team = teams.create('test-team')
    with pytest.raises(teams.RoleNotFoundError):
        teams.invite('test-user', team['id'], role='invalid-role')

def test_teams_role_invalid():
    team = teams.create('test-team')
    with pytest.raises(teams.RoleValueError):
        teams.invite('test-user', team['id'], role='invalid-role-value')

def test_teams_get_members():
    team = teams.create('test-team')
    assert teams.get_members(team['id']) == ['test-user']

def test_teams_get_member():
    team = teams.create('test-team')
    assert teams.get_member(team['id'], 'test-user') == 'admin'

def test_teams_get_roles():
    team = teams.create('test-team')
    assert teams.get_roles(team['id']) == ['admin']

def test_teams_update_member():
    team = teams.create('test-team')
    teams.invite('test-user', team['id'])
    teams.promote('test-user', team['id'])
    assert teams.get_member(team['id'], 'test-user') == 'owner'

def test_teams_get_hierarchy():
    team = teams.create('test-team')
    teams.invite('test-user1', team['id'])
    teams.invite('test-user2', team['id'])
    assert teams.get_hierarchy(team['id']) == {
        'admin': ['test-user1', 'test-user2'],
        'normal': ['test-user1', 'test-user2']
    }
