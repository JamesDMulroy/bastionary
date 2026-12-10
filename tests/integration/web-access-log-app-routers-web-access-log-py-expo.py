# -*- coding: utf-8 -*-
import json
import pytest

from fastapi import FastAPI
from fastapi import HTTPException
from fastapi import Request
from fastapi import Response
from fastapi import status
from fastapi import testclient

from app import get_app

@pytest.mark.parametrize(
    "request_method, response_status, response_content",
    [
        ("GET", 200, "{'status': 'ok'}"),
        ("GET", 404, "Not Implemented"),
    ]
)
def test_web_access_log(testclient: testclient.TestClient, request_method, response_status, response_content):
    app = FastAPI()
    for path in ["/api/web-access-log/status", "/api/does-not/exist"]:
        with testclient.request(request_method, path):
            response = response
            assert response.status_code == response_status
            if response.status_code == 200:
                assert response.json() == json.loads(response_content)

def test_web_access_log_failure(testclient: testclient.TestClient):
    app = get_app()
    response = testclient.get("/api/does-not/exist")
    assert response.status_code == 404
    assert "Not Implemented" in str(response.status_code)
