from typing import Dict

import pytest
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response

from src.main import create_app

def test_patch_manager_status_happy_path():
    from src import schemas
    from src.routers.patch_manager import patch_manager
    app = create_app()
    client = TestClient(app)
    response = client.get("/api/patch-manager/status")
    assert response.status_code == 200
    assert response.json() == {'status': 'ok'}

def test_patch_manager_status_failure_path():
    from src import schemas
    from src.routers.patch_manager import patch_manager
    app = create_app()
    client = TestClient(app)
    response = client.get("/api/patch-manager/status", headers={'Authorization': 'Bearer invalid'})
    assert response.status_code == 401
    assert response.json() == {'error': 'Unauthorized'}
