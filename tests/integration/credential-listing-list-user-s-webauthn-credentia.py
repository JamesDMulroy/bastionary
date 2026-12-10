import pytest

def get_credentials(db):
    # Simulate db query
    return [{"username": "user1"}, {"username": "user2"}]

def test_get_credentials_happy_path():
    db = {"users": get_credentials()}
    result = []
    for user in db["users"]:
        result.append({"username": user["username"]})
    assert result == get_credentials(db)

def test_get_credentials_fail_path():
    db = {"users": []}
    result = []
    for user in db["users"]:
        result.append({"username": user["username"]})
    assert result != get_credentials(db)
