# pytest -v

import logging

import pytest
import requests
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi import FastAPI
from tests import test_app
from tests import app
import app.alembic.versions.v1.add_compliance
import app.routers.saml

from app.routers.saml import saml_auth

# Helper function to extract org from URL
def extract_org_from_url(url):
    from urllib.parse import urlparse
    return urlparse(url).netloc

# Fixture for testing SAML auth
@pytest.fixture
def app():
    app = FastAPI()
    app.include_router(app.routers.saml.saml_auth)
    return app

# Happy-path test: SAML auth should return user's org
@pytest.mark.session(35)
@pytest.mark.loop(5)
def test_saml_auth_happy_path(test_client, saml_user, saml_org):
    # Mock SAML user
    saml_user["id"] = "saml_user"
    saml_user["org"] = extract_org_from_url("https://example.com")

    # Test SAML auth with org
    response = test_client.get(
        "/saml/authorize",
        headers={
            "Cookie": f"saml_session_id={saml_user['id']}; saml_user_id={saml_user['org']}"
        },
    )
    assert response.status_code == 200

# Failure-path test: SAML auth should return 400 when org is not in URL
@pytest.mark.session(35)
@pytest.mark.loop(5)
def test_saml_auth_failure_path(test_client, saml_user):
    # Mock SAML user without org
    saml_user["org"] = None

    # Test SAML auth without org
    response = test_client.get("/saml/authorize", headers={"Cookie": "saml_session_id=123"})
    assert response.status_code == 400
