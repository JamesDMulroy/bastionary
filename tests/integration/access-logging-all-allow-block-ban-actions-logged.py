import pytest

from app.risk_auth import RiskAuth

@pytest.mark.parametrize("action, user, timestamp, result", [
    ("allow", "test_user1", "2023-03-01 10:00:00", "Allowed"),
    ("ban", "test_user1", "2023-03-02 11:00:00", "Blocked"),
    ("block", "test_user1", "2023-03-03 12:00:00", "Blocked"),
])

def test_access_logging():
    auth = RiskAuth()
    result = auth.log_access(action="allow", user="test_user1")
    assert result == "Allowed"
    assert auth.logged_actions == [
        {"action": "allow", "user": "test_user1", "timestamp": "2023-03-01 10:00:00"},
        {"action": "ban", "user": "test_user1", "timestamp": "2023-03-02 11:00:00"},
        {"action": "block", "user": "test_user1", "timestamp": "2023-03-03 12:00:00"},
    ]

@pytest.mark.parametrize("action, user, result", [
    ("ban", "unknown_user", "Blocked"),
])

def test_access_logging_failure():
    auth = RiskAuth()
    with pytest.raises(ValueError):
        auth.log_access(action="ban", user="unknown_user")
