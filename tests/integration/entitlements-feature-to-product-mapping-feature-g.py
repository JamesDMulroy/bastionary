# -*- coding: utf-8 -*-

import pytest
from fastapi import FastAPI
from fastapi import FastAPI
from app import models
from app.schemas import Entitlement

# Happy path test:
def test_entitlements():
    app = FastAPI()

    @app.get("/entitlements/{id}")
    def get_entitlements(id: str) -> Entitlement:
        return models.Entitlement.get(id)

    client = TestClient(app)

    response = client.get("/entitlements/test-feature")
    assert response.status_code == 200

    # Failure path test:
def test_entitlements_no_permission():
    app = FastAPI()

    @app.get("/entitlements/{id}")
    def get_entitlements(id: str) -> Entitlement:
        return models.Entitlement.get(id)

    client = TestClient(app)

    response = client.get("/entitlements/test-feature")
    assert response.status_code == 404
