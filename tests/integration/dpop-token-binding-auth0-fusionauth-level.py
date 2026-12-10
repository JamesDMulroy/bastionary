# test_dpo.py
import pytest
import unittest
from unittest import mock
from pathlib import Path
from fastapi import FastAPI
from fastapi import Request
import auth0
import fusionauth
import numpy as np

class TestDPoPBind:
    def setup(self):
        self.app = FastAPI()
        self.app.dependency_injector.bring(
            auth0.DPoPAuth0,
            auth0.DPoPAuth0Config
        )
        self.user_id = "testuser"
        self.access_token = "test-access-token"
        self.refresh_token = "test-refresh-token"

    def test_happy_path(self):
        # Arrange
        auth0_user = {
            "sub": self.user_id,
            "iat": 0,
            "exp": 0,
            "acr": "access_token"
        }
        # Act
        user = self.app.dependency_injector.get(
            auth0.DPoPAuth0
        ).bind_auth0(
            self.user_id, 
            self.access_token, 
            self.refresh_token
        )
        # Assert
        assert user is not None
        assert user["sub"] == self.user_id
        assert "iat" in user

    def test_fail_no_access_token(self):
        # Arrange
        # Act
        with pytest.raises(auth0.DPoPAuth0Error):
            self.app.dependency_injector.get(
                auth0.DPoPAuth0
            ).bind_auth0(
                self.user_id, 
                "", 
                self.refresh_token
            )

    def test_fail_no_refresh_token(self):
        # Arrange
        # Act
        with pytest.raises(auth0.DPoPAuth0Error):
            self.app.dependency_injector.get(
                auth0.DPoPAuth0
            ).bind_auth0(
                self.user_id, 
                self.access_token, 
                ""
            )
