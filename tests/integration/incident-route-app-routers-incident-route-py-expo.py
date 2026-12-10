import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/incident-route/status")
async def get_incident_route_status():
    return {"status": "ok"}

@pytest.mark.parametrize("status", ["ok", "error"])
def test_incident_route_status(status):
    client = TestClient(app)
    response = client.get("/api/incident-route/status")
    assert response.status_code == 200
    assert response.json()["status"] == status

@pytest.mark.parametrize("status", ["ok", "error"])
def test_incident_route_status_error(status):
    app = FastAPI()
    app.add_exception_handler(HTTPException)
    client = TestClient(app)
    response = client.get("/api/incident-route/status")
    assert response.status_code == 200
    assert response.json()["status"] == status
