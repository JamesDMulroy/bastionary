import pytest

from fastapi import FastAPI
from fastapi.test import client
from tests.test_base import TestBase

async def test_jit_grant_status_success():
    # Arrange
    app = FastAPI()
    app.dependency_injector = TestBase.get_dependency_injector()
    client = client(app)

    # Act
    response = await client.get("/api/just-in-time-grant/status")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

async def test_jit_grant_status_unavailable():
    # Arrange
    app = FastAPI()
    app.dependency_injector = TestBase.get_dependency_injector()
    client = client(app)

    # Act
    response = await client.get("/api/just-in-time-grant/status")

    # Assert
    assert response.status_code != 200
