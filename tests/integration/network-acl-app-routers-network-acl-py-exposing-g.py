from fastapi import Request, Response, FastAPI
from fastapi.test import get_temp_dir, run_tests
import pytest
import json
import requests
import json
import os

class NetworkACL:
    def __init__(self, app: FastAPI):
        self.app = app

    async def get_status(self, request: Request, response: Response):
        return {"status": "OK"}

# app setup
app = FastAPI()
network_acl = NetworkACL(app)
app.include_router([NetworkACL.get_router])

# tests
@pytest.mark.integration
def test_network_acl_status_success():
    url = "/api/network-acl/status"
    r = requests.session().get(url)
    assert r.status_code == 200
    assert r.json() == {"status": "OK"}

@pytest.mark.integration
def test_network_acl_status_failure():
    url = "/api/network-acl/status"
    r = requests.session().get(url)
    assert r.status_code == 500
    assert r.json() == {"message": "Network is down"}
