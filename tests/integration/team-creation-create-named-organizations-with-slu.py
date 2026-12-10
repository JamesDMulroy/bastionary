import pytest
from unittest.mock import patch

# Test that a team is created correctly
@pytest.mark.parametrize("team_name,expected_result", [
    ("Team A", "Team A"),
    ("Test Team", "Test Team"),
    ("Hello World", "Hello World")
])
def test_create_team_success(team_name, expected_result):
    from app import create_team
    with patch('builtins.input', return_value=team_name):
        result = create_team()
        assert result == expected_result

# Test that an empty team name is not created
def test_create_team_empty_name():
    from app import create_team
    with patch('builtins.input', return_value=''):
        result = create_team()
        assert result == ''
