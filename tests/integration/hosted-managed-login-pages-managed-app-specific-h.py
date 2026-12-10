# -*- coding: utf-8 -*-
"""
integration tests for managed login pages
"""

import pytest
from app.services.managed_login import ManagedLogin
from fastapi import FastAPI

class TestManagedLogin:
    def test_managed_login_success(self, app: FastAPI):
        # create a managed login page with a custom branding
        managed_login = ManagedLogin(branding={"name": "Test App", "logo": "/images/logo.png"})

        # create a fastapi app with managed login
        app = FastAPI()
        app.mount("/login", managed_login)

        # create a test client
        test_client = TestClient(app)

        # login successfully
        response = test_client.post("/login",
                                headers={"User-Agent": "TestUser"},
                                data={"username": "testuser", "password": "testpassword"})

        # assert login success
        assert response.status_code == 200
        assert response.json() == {"user_id": "123"}

        # test that the provider display is correct
        assert response.headers["X-App-Provider"] == "Test App"

    def test_managed_login_failure(self, app: FastAPI):
        # create a managed login page with a custom branding
        managed_login = ManagedLogin(branding={"name": "Test App", "logo": "/images/logo.png"})

        # create a fastapi app with managed login
        app = FastAPI()
        app.mount("/login", managed_login)

        # create a test client
        test_client = TestClient(app)

        # login with wrong credentials
        response = test_client.post("/login",
                                 headers={"User-Agent": "TestUser"},
                                 data={"username": "wronguser", "password": "wrongpassword"})

        # assert login failure
        assert response.status_code == 401
        assert response.json() == {"error": "Invalid credentials"}
