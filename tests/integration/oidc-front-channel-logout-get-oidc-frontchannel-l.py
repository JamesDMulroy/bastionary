from fastapi import FastAPI, HTTPException
import pytest
from fastapi import status
from fastapi.testclient import TestClient
from fastapi.security import OAuth2PasswordBearer
from fastapi.security import Security
from fastapi.security import HTTPBasicAuth


class TestOidcFrontchannelLogout:
    def test_oidc_frontchannel_logout_success(self):
        # setup test environment
        self.app = FastAPI()
        self.app.openapi = {
            "/oidc/frontchannel-logout": {
                "get": {
                    "security": [
                        OAuth2PasswordBearer,
                    ],
                },
            }
        }
        self.app.add_api(self.openapi)
        self.app.add_api(
            {
                "summary": "oidc Frontchannel-logout",
                "description": "oidc Frontchannel-logout",
                "endpoint": {
                    "get": {
                        "description": "Frontchannel-logout",
                        "responses": {
                            "200": {
                                "description": "Logout successful",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "status": {
                                            "type": "string",
                                            "description": "status",
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            },
        )
        self.app.add_middleware(
            "cors"
        )
        self.app.add_middleware(
            "oidc"
        )
        self.app.mount("/oidc/endpoint", OIDC)
        self.client = TestClient(self.app)
        # create a client
        client = self.client


        # create a sessionid
        session_id = "1234"


        # create a post request with session id
        response = self.client.get("/oidc/frontchannel-logout", headers={"Cookie": "session_id=" + session_id})
        # verify that the response was 200 OK
        assert response.status_code == status.HTTP_200_OK
        # verify that the response contains a logout status
        assert response.json()["status"] == "logout successful"


    def test_oidc_frontchannel_logout_failure(self):
        # setup test environment
        self.app = FastAPI()
        self.app.openapi = {
            "/oidc/frontchannel-logout": {
                "get": {
                    "security": [
                        OAuth2PasswordBearer,
                    ],
                },
            },
        }
        self.app.add_api(self.openapi)
        self.app.add_api(
            {
                "summary": "oidc Frontchannel-logout",
                "description": "oidc Frontchannel-logout",
                "endpoint": {
                    "get": {
                        "description": "Frontchannel-logout",
                        "responses": {
                            "401": {
                                "description": "Unauthorized",
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "error": {
                                            "type": "string",
                                            "description": "error",
                                        },
                                    },
                                },
                            },
                        },
                    },
                },
            },
        )
        self.app.add_middleware(
            "cors"
        )
        self.app.add_middleware(
            "oidc"
        )
        self.app.mount("/oidc/endpoint", OIDC)
        self.client = TestClient(self.app)
        # create a client
        client = self.client
        # create a post request with invalid session id
        response = self.client.get(
            "/oidc/frontchannel-logout",
            headers={"Cookie": "InvalidSessionId"},
        )
        # verify that the response was 401 Unauthorized
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        # verify that the response contains an error message
        assert response.json()["error"] == "Invalid session id"
