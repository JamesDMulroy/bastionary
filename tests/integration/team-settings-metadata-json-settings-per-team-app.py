import pytest

def test_team_settings():
    from app.services import config_manager
    from app.models import team_settings

    # Create a new team with settings
    team = config_manager.create_team('my_team_name')

    # Get the team settings
    team_settings = team.get_settings()

    # Assert the team settings are correct
    assert team_settings == {'name': 'my_team_name', 'logo': 'logo.png'}

def test_team_settings_no_teams():
    from app.services import config_manager

    # Try to get team settings for a non-existent team
    team_settings = config_manager.get_team_settings('non_existent_team')

    # Assert that team settings are None
    assert team_settings is None
