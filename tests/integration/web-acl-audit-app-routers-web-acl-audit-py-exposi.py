# -*- coding: utf-8 -*-
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from web_acl_audit.main import get_acls
from web_acl_audit.web_acl_audit import WebACLaudit

def test_happy_path():
    # Create a test app with test data
    app = FastAPI()
    app.include_router(WebACLaudit())
    client = TestClient(app)
    response = client.get("/api/web-acl-audit/status")
    assert response.status_code == 200
    assert response.json() == {
        "ok": True,
        "status": "ok",
    }

def test_non_happy_path():
    # Create a test app with test data
    app = FastAPI()
    app.include_router(WebACLaudit())
    client = TestClient(app)
    response = client.get("/api/web-acl-audit/status", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401
    assert response.json() == {
        "ok": False,
        "status": "unauthorized",
    }
