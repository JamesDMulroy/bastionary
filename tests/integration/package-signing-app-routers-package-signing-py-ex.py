import pytest

from fastapi import FastAPI
from fastapi import status_codes
from fastapi import responses

app = FastAPI()

@app.get("/api/package-signing/status")
def get_status():
    return {"status": "OK"}

@pytest.mark.parametrize(
    "test_get_status",
    [
        (200, "OK"),
    ]
)
def test_get_status(client):
    response = client.get("/api/package-signing/status")
    assert response.status_code == 200
    assert response.json()["status"] == "OK"

def test_get_status_non_ok_status_code(client):
    response = client.get("/api/package-signing/status")
    assert response.status_code == 500
    assert response.json() == {"error": "internal server error"}
