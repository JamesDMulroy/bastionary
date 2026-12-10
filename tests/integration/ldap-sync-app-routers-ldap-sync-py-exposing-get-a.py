import pytest
from fastapi import FastAPI
from fastapi import status
from fastapi.test import get_test_client
from fastapi import Request
from typing import Dict

app = FastAPI()
from app.routers.ldap_sync import ldap_sync

@app.on_exception_request(
    url="api/ldap-sync/status",
    method="get",
    expected_status_code=status.HTTP_200_OK
)
def test_ldap_sync_happy_path():
    client = get_test_client(app)
    response = client.get("/api/ldap-sync/status")
    assert response.status_code == status.HTTP_200_OK

@app.on_exception_request(
    url="api/ldap-sync/status",
    method="get",
    expected_status_code=status.HTTP_401_UNAUTHORIZED
)
def test_ldap_sync_fail_path():
    client = get_test_client(app)
    response = client.get("/api/ldap-sync/status", headers={"Authorization": "Bearer invalid_token"})
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
