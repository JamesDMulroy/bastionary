# tests/test_referrer_policy.py

import pytest
import re
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from fastapi import Security
from fastapi import FastAPI
from fastapi import Request
from fastapi import Response

from fastapi.security import referrer_policy

def test_referrer_policy_happy_path():
    # Given: app with referrer-policy middleware
    app = FastAPI()
    app.add_middleware(
        referrer_policy.Middleware(
            referrer_policy="strict",
            header_name="Referrer-Policy",
            header_value="strict"
        )
    )

    # When: request sent with referrer header
    class TestRequest(Request):
        def __init__(self, method, url, headers):
            self.method = method
            self.url = url
            self.headers = headers

    # Act: run request through middleware
    req = TestRequest("GET", "http://example.com", {"Referrer-Policy": "strict"})
    res = app.awesome_router.match(req)

    # Assert: response header contains expected value
    assert "Referrer-Policy" in res.headers
    assert res.headers["Referrer-Policy"] == "strict"

def test_referrer_policy_failure_path():
    # Given: app without referrer-policy middleware
    app = FastAPI()

    # When: request sent without referrer header
    class TestRequest(Request):
        def __init__(self, method, url, headers):
            self.method = method
            self.url = url
            self.headers = headers

    # Act: run request through app (should return 500)
    req = TestRequest("GET", "http://example.com", {})
    res = app.awesome_router.match(req)
    assert res.status_code == 500
