#!/usr/bin/env python
# security_headers_test.py

import pytest
from fastapi import FastAPI
from fastapi.middleware.security_headers import SecurityHeadersMiddleware

app = FastAPI()

app.add_middleware(SecurityHeadersMiddleware)

def test_security_headers_happy_path():
    client = TestClient(app)
    response = client.get('/')
    assert response.status_code == 200
    assert 'X-Frame-Options' in response.headers

def test_security_headers_failure_path():
    client = TestClient(app)
    response = client.get('/', headers={'X-Frame-Options': 'DENY'})
    assert response.status_code == 500
