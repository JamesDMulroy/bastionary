import pytest
from unittest.mock import patch
from config import Config
from services.social_auth import SocialAuth
from routers.social_auth import SocialAuthRouter

class TestSocialAuth:
    def test_happy_path(self, client, db):
        # Mock social auth client response
        auth_client = {
            "access_token": "test-access-token",
            "expires_at": 1643029765,
            "token_type": "test-token-type"
        }

        # Create a social auth instance with a user id of 1
        social_auth = SocialAuth(1)

        # Create a mock request context
        from fastapi import FastAPI
        app = FastAPI()
        router = SocialAuthRouter(social_auth)
        request = {
            "headers": {
                "Authorization": "Bearer test-access-token"
            },
            "user": "test-user"
        }

        # Test that a GET to /social-auth/1 works
        with patcher.patch("services.social_auth.get_social_auth_by_user_id"):
            response = client.get("/social-auth/1")
            assert response.status_code == 200

        # Test that a POST to /social-auth/1 works
        with patcher.patch("services.social_auth.get_social_auth_by_user_id"):
            response = client.post("/social-auth/1", json={"test": "data"})
            assert response.status_code == 200

    def test_failure_path(self, client, db):
        # Create a social auth instance with a user id of 2
        social_auth = SocialAuth(2)

        # Create a mock request context with no Bearer token
        request = {
            "user": "test-user"
        }

        # Test that a GET to /social-auth/2 fails due to lack of Bearer token
        response = client.get("/social-auth/2")
        assert response.status_code == 401

        # Test that a POST to /social-auth/2 fails due to lack of Bearer token
        response = client.post("/social-auth/2", json={"test": "data"})
        assert response.status_code == 401
