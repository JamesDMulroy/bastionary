from fastapi import status
from fastapi import FastAPI
from pytest import mark
from pytest import main as _test
import json
import responses

app = FastAPI()

@app.get("/api/dlp-action/status")
def get_dlp_status():
    return status

@test("test_get_dlp_status")
def test_get_dlp_status(test_client):
    response = test_client.get("/api/dlp-action/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@test("test_get_dlp_status_invalid")
def test_get_dlp_status_invalid(test_client):
    response = test_client.get("/api/dlp-action/status")
    assert response.status_code == 500
    assert response.json()["error"] == "Invalid request"
