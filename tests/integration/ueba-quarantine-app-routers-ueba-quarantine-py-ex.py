# -*- coding: utf-8; py_compile: 3.8

from fastapi import FastAPI
from fastapi import status as http_status
from fastapi import HTTPException, Query, Path, Depends
from fastapi.test import Client
from pydantic import BaseModel

app = FastAPI()

class UBAQuarantine(BaseModel):
    quarantine_status: int

router = APIRouter(default=UbaAPI)

@router.get("/api/ueba-quarantine/status")
async def get_quarantine_status(
    query: Optional[str] = Query(default="default_status"),
):
    return {
        "status": query
    }

def test_get_quarantine_status_happy_path():
    client = test_client()
    response = client.get("/api/ueba-quarantine/status")
    assert response.status_code == http_status.HTTP_200_OK
    assert response.json() == {"status": "default_status"}

def test_get_quarantine_status_failure_path():
    client = test_client()
    response = client.get("/api/ueba-quarantine/status?status=not_found")
    assert response.status_code == http_status.HTTP_400_BAD_REQUEST
