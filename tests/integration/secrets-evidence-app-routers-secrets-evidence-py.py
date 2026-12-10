import pytest
from fastapi import FastAPI
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from fastapi.responses import Response
from fastapi.testclient import Client
from fastapi import status
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/secrets-evidence/status")
async def get_status():
    # dummy implementation
    return JSONResponse({"status": "ok"})

@pytest.markFASTAPIAPP
def test_get_status_success():
    response = Client().get("/api/secrets-evidence/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

@pytest.markFASTAPIAPP
def test_get_status_not_found():
    response = Client().get("/api/secrets-evidence/not-found")
    assert response.status_code == 404
