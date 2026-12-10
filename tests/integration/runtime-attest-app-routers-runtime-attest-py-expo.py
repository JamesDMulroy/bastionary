# pytest -p no:all -s tests/test_runtime_attest.py

import pytest
from fastapi import FastAPI
from tests.testutils import app
from tests.testutils import assert_api
from fastapi import HTTPException
from requests import Request

def test_happy_path_status():
    # Given
    url = "/api/runtime-attest/status"
    app1 = FastAPI()
    app1.add_api(app.router)

    # When
    req = Request(method="GET", url=url)
    resp = app1.make_request(req)

    # Then
    assert resp.status_code == 200

def test_failure_path_status_404():
    # Given
    url = "/api/runtime-attest/status/unknown"
    app1 = FastAPI()
    app1.add_api(app.router)

    # When
    req = Request(method="GET", url=url)
    try:
        resp = app1.make_request(req)
        assert False
    except Exception as e:
        assert isinstance(e, HTTPException)
        assert "404" in str(e)
