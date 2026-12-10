from fastapi import FastAPI
import pytest
import json
import responses
from app import router, get_db
from main import get_settings

app = FastAPI()
router = fastapi.APIRouter()
router.include_router(app.get_routers())

def test_lifecycle_audit_status_success(get_db, client):
    get_db()
    response = client.get("/api/lifecycle-audit/status")
    assert response.status_code == 200

def test_lifecycle_audit_status_failure(get_db, client):
    get_db()
    response = client.get("/api/lifecycle-audit/status")
    assert response.status_code == 500
