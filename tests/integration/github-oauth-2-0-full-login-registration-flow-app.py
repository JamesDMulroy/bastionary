# test_social_auth.py
import pytest
import pytest
import requests

from app import services

@pytest.mark.parametrize("flow_name, provider, username, password, auth_data", [
    ("login", "github", "username", "password", {
        "access_token": "12345"
    }),
    ("register", "github", "username", "password", {
        "access_token": "67890",
        "user_id": "12345"
    })
])
def test_github_oauth_flow(flow_name, provider, username, password, auth_data):
    if flow_name == "register":
        services.github_register(username, password)
    services.github_oauth(provider, username, password)
    assert auth_data == services.get_github_access_token()

def test_github_oauth_flow_failure():
    with pytest.raises(requests.exceptions.RequestException):
        services.github_oauth("github", "invalid", "invalid")
