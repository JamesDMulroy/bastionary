# -*- coding: utf-8 -*-

import pytest
from fastapi import status, FastAPI
from fastapi import FastAPI

from app import routers
from app import settings
from app import db

def test_ddos_mitigation_status_get_success():
    client = Client(
        base_url="http://testserver.com/api/ddos-mitigation/status"
    )
    response = client.get("/api/ddos-mitigation/status")
    assert response.status_code == 200
    assert response.json == {
        "status": "ok"
    }

def test_ddos_mitigation_status_get_not_found():
    client = Client(
        base_url="http://testserver.com/api/ddos-mitigation/status"
    )
    response = client.get("/api/ddos-mitigation/status")
    assert response.status_code == 404
    assert response.json == {
        "message": "Not Found"
    }
