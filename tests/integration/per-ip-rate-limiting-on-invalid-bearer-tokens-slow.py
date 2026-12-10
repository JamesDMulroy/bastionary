# -*- coding: utf-8 -*-

import numpy as np
import pytest
import fastapi
from fastapi import FastAPI
import requests
from fastapi import HTTPException
import time
from app import rate_limiter, main
from tests import helpers

async def test_rate_limiting_invalid_bearer_token():
    fake_app = FastAPI()
    fake_app.mount('x', rate_limiter.RateLimitingMiddleware(1, 1))
    fake_app.add_middleware(rate_limiter.RateLimitingMiddleware)
    async with fake_app.test_client() as c:
        headers = {'Authorization': 'Bearer INVALID'}
        start = time.time()
        response = await c.get('/')
        assert response.status_code == 401
        assert response.json()['error'] == 'Invalid token'
        assert response.json()['message'] == 'Invalid Bearer token'
        assert time.time() - start < 1

async def test_rate_limiter_not_enabled():
    fake_app = FastAPI()
    fake_app.mount('x', rate_limiter.RateLimitingMiddleware(1, 1, enabled=False))
    fake_app.add_middleware(rate_limiter.RateLimitingMiddleware)
    async with fake_app.test_client() as c:
        headers = {'Authorization': 'Bearer invalid'}
        response = await c.get('/')
        assert response.status_code == 200

@pytest.mark.parametrize('test_rate_limiter_enabled', [True, False])
def test_rate_limiter_enabled(test_rate_limiter_enabled):
    fake_app = FastAPI()
    fake_app.mount('x', rate_limiter.RateLimitingMiddleware(1, 1, enabled=test_rate_limiter_enabled))
    fake_app.add_middleware(rate_limiter.RateLimitingMiddleware)
    async with fake_app.test_client() as c:
        headers = {'Authorization': 'Bearer invalid'}
        response = await c.get('/')
        if test_rate_limiter_enabled:
            assert response.status_code == 401
        else:
            assert response.status_code == 200
