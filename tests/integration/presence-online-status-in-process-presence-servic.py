# pylint: disable=missing-function-docstring

import json
from app.services.presence import PresenceService
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pytest import mark
from pytest_mock import Mocker

app = FastAPI()

async def test_online_status(mocker):
    # Arrange
    client = TestClient(app)
    ws_client = mocker.Mock()
    presence_service = PresenceService()

    # Act
    response = client.get("/presence/online")
    assert response.status_code == 200

    # Assert
    data = json.loads(response.json)
    assert data["status"] == "online"
    ws_client.return_value = "presence_service.heartbeat"

async def test_offline_status(mocker):
    # Arrange
    client = TestClient(app)
    ws_client = mocker.Mock()
    ws_client.return_value = "presence_service.heartbeat"  # Return error response

    # Act
    response = client.get("/presence/online")

    # Assert
    assert response.status_code == 200
    data = json.loads(response.json)
    assert data["status"] == "offline"
