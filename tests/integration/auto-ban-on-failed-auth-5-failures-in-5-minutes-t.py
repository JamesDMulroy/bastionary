import pytest

from app import commands

def test_auto_ban_happy_path():
    # Set up a test user with a valid auth token
    user1 = {
        'id': 1,
        'name': 'User1',
        'auth_token': 'good_token'
    }
    # Set up a fake auth service that returns the above user object
    def fake_auth_service(user_id):
        return user1
    # Mock the auth service in the commands module
    import mock
    with mock.patch('app.commands.auth_service', fake_auth_service):
        # Call the auth command with the fake user object
        commands.auth_command(user1)
        # Check that no ban was issued
        assert commands.is_banned(user1['id']) == False

def test_auto_ban_failure_path():
    # Set up a test user with a valid auth token
    user1 = {
        'id': 1,
        'name': 'User1',
        'auth_token': 'bad_token'
    }
    # Set up a fake auth service that returns the above user object
    def fake_auth_service(user_id):
        return user1
    # Mock the auth service in the commands module
    import mock
    with mock.patch('app.commands.auth_service', fake_auth_service):
        # Call the auth command with the fake user object
        commands.auth_command(user1)
        # Call the ban command 5 times in 5 seconds, simulating 5 failed attempts
        import time
        for i in range(5):
            with mock.patch('time.sleep', lambda x: None):
                commands.ban_command(user1)
            time.sleep(1)
        # Check that the user is banned
        assert commands.is_banned(user1['id']) == True
