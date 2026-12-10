import pytest
from app.commands import definitions
from app import commands  # NOQA: 0404

# Fixture data
login_event = {'ip': '1.2.3.4', 'device': 'some-device', 'timestamp': '2022-01-01 12:00:00'}

def test_login_history_happy_path():
    result = commands.login_history('2022-01-01 12:00:00')
    assert result == [
        {'ip': '1.2.3.4', 'device': 'some-device', 'timestamp': '2022-01-01 12:00:00'}
    ]

def test_login_history_bad_timestamp():
    result = commands.login_history('invalid-timestamp')
    assert result == []
