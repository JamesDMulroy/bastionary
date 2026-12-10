# test_command_audit.py

from httpx import HTTPError
from fastapi import FastAPI
from fastapi import status
from fastapi import Response
from fastapi import HTTPException
from fastapi import FastAPI
from fastapi import APIRouter
from fastapi import status
from fastapi import Response
from fastapi import HTTPException
from pytest import main
from pytest import mark
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/command-audit/status")
async def command_audit_status():
    return {"status": 1}

def test_command_audit_status():
    res = client.get("/api/command-audit/status", headers={"Accept": "application/json"})
    assert res.status_code == 200
    assert res.json() == {"status": 1}

def test_command_audit_status_invalid_token():
    client.get("/api/command-audit/status", headers={"Accept": "application/json", "Authorization": "invalid-token"})
    assert res.status_code == 401
    assert res.json() == {"error": "Invalid token"}
