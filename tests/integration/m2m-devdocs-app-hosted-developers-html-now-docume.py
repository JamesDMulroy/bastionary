from fastapi import FastAPI
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi import FastAPI
import pytest
import os
import json

# Test data
app_url = "https://example.com/api"
auth_url = "https://example.com/auth"
client_id = "my_client_id"
client_secret = "my_client_secret"
key = "my_key"

# Fixture data
fixtures = {
    "app": {
        "id": "my_app_id",
        "name": "My App",
        "version": "1.0"
    },
    "auth": {
        "url": "https://example.com/auth",
        "client_id": "my_client_id",
        "client_secret": "my_client_secret"
    }
}

class MockClient:
    async def get_user_id(self, app_url):
        return "my_user_id"

def mock_get_client(app: FastAPI, user_id: str):
    return MockClient(app, user_id)

def mock_get_m2m_app(app: FastAPI, user_id: str):
    return {
        "id": fixtures["app"]["id"],
        "name": fixtures["app"]["name"],
        "version": fixtures["app"]["version"]
    }

def mock_get_m2m_app_with_token(app: FastAPI, user_id: str):
    m2m_app = mock_get_m2m_app(app, user_id)
    m2m_app["token"] = "m2m_token"
    return m2m_app

def mock_get_m2m_app_with_dpop_token(app: FastAPI, user_id: str):
    m2m_app = mock_get_m2m_app(app, user_id)
    m2m_app["token"] = "m2m_token"
    m2m_app["dpop"] = True
    return m2m_app

def test_m2m_app(app: FastAPI):
    client = mock_get_client(app, "my_user_id")
    response = client.get("/auth/credentials/my_app_id")
    assert response.status_code == 200

    response = app.test_client().get("/hosted/developers.html")
    assert response.status_code == 200
    assert response.request_url == "https://example.com/api/hosted/developers.html"

    response = app.test_client().post(
        "/register",
        headers={"Authorization": "Bearer my_access_token"},
        json={
            "client_id": fixtures["auth"]["client_id"],
            "client_secret": fixtures["auth"]["client_secret"]
        }
    )
    assert response.status_code == 201

    response = client.get("/m2m/credentials")
    assert response.status_code == 200

    response = app.test_client().post(
        "/m2m/credentials",
        headers={"Authorization": "Bearer my_access_token"},
        json={"key": key, "app_id": fixtures["app"]["id"]}
    )
    assert response.status_code == 201

    response = app.test_client().post(
        "/m2m/credentials",
        headers={"Authorization": "Bearer my_access_token"},
        json={"key": key, "app_id": fixtures["app"]["id"]},
        cookies={"dpop": "m2m_token"}
    )
    assert response.status_code == 201

    response = app.test_client().get("/m2m/credentials/123456")
    assert response.status_code == 200

    response = client.get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key?access_token=123456")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key?access_token=abc")
    assert response.status_code == 401

    response = app.test_client().get("/m2m/credentials/123456?access_token=123456")
    assert response.status_code == 200

    response = app.test_client().get("/m2m/credentials/123456?access_token=abc")
    assert response.status_code == 401

def test_m2m_app_with_dpop(app: FastAPI):
    client = mock_get_client(app, "my_user_id")
    response = client.get("/auth/credentials/my_app_id")
    assert response.status_code == 200

    response = app.test_client().get("/hosted/developers.html")
    assert response.status_code == 200
    assert response.request_url == "https://example.com/api/hosted/developers.html"

    response = client.get("/m2m/credentials")
    assert response.status_code == 200

    response = app.test_client().get("/m2m/credentials")
    assert response.status_code == 200

    response = app.test_client().get("/m2m/credentials/123456")
    assert response.status_code == 200

    response = app.test_client().post(
        "/m2m/credentials",
        headers={"Authorization": "Bearer my_access_token"},
        json={"key": key, "app_id": fixtures["app"]["id"]}
    )
    assert response.status_code == 201

    response = app.test_client().post(
        "/m2m/credentials",
        headers={"Authorization": "Bearer my_access_token"},
        json={"key": key, "app_id": fixtures["app"]["id"]},
        cookies={"dpop": "m2m_token"}
    )
    assert response.status_code == 201

    response = app.test_client().get("/m2m/credentials/123456")
    assert response.status_code == 200

    response = client.get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key?access_token=123456")
    assert response.status_code == 200

    response = app.test_client().get("/app/rotate_key?access_token=abc")
    assert response.status_code == 401

    response = app.test_client().get("/m2m/credentials/123456?access_token=123456")
    assert response.status_code == 200

    response = app.test_client().get("/m2m/credentials/123456?access_token=abc")
    assert response.status_code == 401
