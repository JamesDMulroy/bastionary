from fastapi import status
from fastapi import HTTPException
from fastapi.test import get_clinic_app
from fastapi_testclient import Client

app = get_clinic_app()

def test_status_success():
    response = Client().get(
        "/api/exec-protect/status",
        headers={ "Authorization": "Bearer 123456" },
        cookies={}
    )
    assert response.status_code == 200

def test_status_unauth():
    response = Client().get(
        "/api/exec-protect/status"
    )
    assert response.status_code == 401
