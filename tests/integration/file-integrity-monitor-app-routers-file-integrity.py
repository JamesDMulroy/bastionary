from fastapi import status
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
import pytest
import requests
from fastapi import APIRouter
from fastapi import HTTPException

app = FastAPI()
router = APIRouter(prefix="/api")

@app.get("/file-integrity-monitor/status")
async def get_file_integrity_monitor_status(request: Request):
    return "OK"

def test_happy_path_status():
    response = requests.get("http://localhost:8000/api/file-integrity-monitor/status")
    assert response.status_code == 200

def test_failure_path_status():
    response = requests.get("http://localhost:8000/api/file-integrity-monitor/failed")
    assert response.status_code == 404
