# test_member_removal.py

import pytest
from app.services.auth_hooks import remove_user_from_team, get_user_by_name

def test_remove_user_from_team_happy_path():
    # Set up a test user and team
    user_name = "test_user"
    team_name = "test_team"
    # Call remove_user_from_team
    remove_user_from_team(user_name, team_name)
    # Check that the user is no longer in the team
    assert get_user_by_name(user_name, team_name) is None

def test_remove_user_from_team_invalid_user():
    # Set up a test team
    team_name = "test_team"
    # Test with an invalid user
    remove_user_from_team("non_existent_user", team_name)
    # Check that the function does not raise an error
    # Check that the team has not changed
    assert get_user_by_name("non_existent_user", team_name) is not None
