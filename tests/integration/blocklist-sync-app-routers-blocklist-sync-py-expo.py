# test_blocklist_sync.py

import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import responses
from fastapi import Request
from fastapi import Response
from fastapi import APIRoute
from fastapi import Depends
from fastapi import Route
from fastapi import Path
from fastapi import HTTPHeader
from fastapi import HTTPStatus
import responses

app = FastAPI()

# Define route
route = APIRoute(
    path="/api/blocklist-sync/status",
    endpoint="blocklist_sync_status",
    methods=["GET"],
    handler=handlers.get_status,
    dependencies=None,
)

# Get status
async def get_status(request: Request) -> Response:
    return Response(
        status_code=200,
        media_type="application/json",
        content={
            "status": "OK"
        }
    )

# Tests
def test_blocklist_sync_status():
    # Arrange
    client = responses.FastHTTPClient()

    # Act
    response = client.get(
        url="http://test-server/api/blocklist-sync/status",
        headers={HTTPHeader.HOST: "test-server"},
    )

    # Assert
    assert response.status_code == 200
    assert response.media_type == "application/json"
    assert response.json() == {"status": "OK"}

def test_blocklist_sync_status_unavailable():
    # Arrange
    app.dependency_overrides = {
        "blocklist_sync": None
    }

    # Act
    response = responses.FastHTTPClient().get(
        url="http://test-server/api/blocklist-sync/status",
        headers={HTTPHeader.HOST: "test-server"},
    )

    # Assert
    assert response.status_code == 503
    assert response.media_type is None
    assert response.json() is None

# Close the app to run the tests
def close_app():
    if hasattr(app, "close"):
        app.close()
    else:
        import warnings
        warnings.warn(
            "No close method found on app instance."
        )
