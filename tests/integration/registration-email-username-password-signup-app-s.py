"""Integration tests for webauthn service."""
import pytest
import responses

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import status
from fastapi import headers
from fastapi import JSON
from sqlalchemy import create_engine
from sqlalchemy import orm
from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String

from app import services
from app import models
from app import schemas
from app import settings

def test_webauthn_success(services: FastAPI) -> None:
    """Test that we can login and get a session."""
    # Create a user
    user = services.webauthn_service.create_user(
        username="testuser",
        email="test@example.com",
        password="password123",
    )

    # Login and get session
    response = services.webauthn_service.login(
        username="testuser",
        password="password123",
    )

    # Validate session
    assert response.status_code == status.HTTP_SUCCESSFUL
    assert response.json()["session"]

    # Get session again
    response = services.webauthn_service.get_session(user_id=1)

    # Validate response
    assert response.json()["session"] == "test_session"

def test_webauthn_fail(services: FastAPI) -> None:
    """Test that we cannot login with bad credentials."""
    # Login with invalid credentials
    with services.webauthn_service.dependency_injector.push(
        raise_error=True, 
    ):
        response = services.webauthn_service.login(
            username="wronguser",
            password="wrongpassword",
        )
    # Validate response
    assert response.status_code == status.HTTP_UNAUTHORIZED
