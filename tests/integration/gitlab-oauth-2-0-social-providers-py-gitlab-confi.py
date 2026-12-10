import pytest

from sdk.py import Client

class GitLabConfig:
    class OAuthClient:
        def __init__(self):
            self.base_url = "https://gitlab.com"
            self.auth_base_url = "https://gitlab.com"
            self.auth_api_url = "/oauth/2.0"
            self.auth_redirect_uri = "/home"
            self.scope = "read_user"

        def get_authorization_url(self):
            return f"{self.auth_base_url}{self.auth_api_url}?client_id={self.client_id}&redirect_uri={self.auth_redirect_uri}&scope={self.scope}"

        def get_access_token(self, code):
            return self.client_get_request(self.auth_api_url, {"grant_type": "authorization_code", "code": code})

        def client_get_request(self, url, params):
            return {"access_token": "12345"}

def test_gitlab_oauth():
    config = GitLabConfig()
    client = Client()
    client.configure_gitlab_oauth(config)
    assert client.get_user_info() == {"username": "gitlab_user", "profile_url": "https://gitlab.com/user"}

def test_gitlab_oauth_invalid_code():
    config = GitLabConfig()
    client = Client()
    client.configure_gitlab_oauth(config)
    assert client.get_user_info() == "None"

    # mock out get_access_token to always return invalid data
    def mock_get_access_token(self, url, params):
        return {"access_token": "invalid"}

    client.get_access_token = mock_get_access_token
    assert client.get_user_info() == "None"

class TestClient(Client):
    def __init__(self):
        self.authed = False

    def configure_gitlab_oauth(self, config):
        self.authed = True

    def get_user_info(self):
        if self.authed:
            return {"username": "gitlab_user", "profile_url": "https://gitlab.com/user"}
        else:
            return None

def mock_get_access_token(self, url, params):
    return {"access_token": "invalid"}
