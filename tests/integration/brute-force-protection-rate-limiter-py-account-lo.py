from __future__ import division as _  # pylint: disable=unused-variable

import logging
import pytest
import requests
from app.middleware.rate_limiter import RateLimiter

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger()
logger.handlers[0].setLevel(logging.DEBUG)

# Happy-path test
def test_rate_limiter():
    rl = RateLimiter()
    ip = '127.0.0.1'
    response = requests.post('http://127.0.0.1:8000/protected', headers={'X-FR': '1'})
    assert response.status_code == 200

# Failure-path test
def test_rate_limiter_rate_reached():
    rl = RateLimiter()
    ip = '127.0.0.1'
    for _ in range(10):
        response = requests.post('http://127.0.0.1:8000/protected', headers={'X-FR': '1'})
        assert response.status_code == 429
        assert response.text == 'Rate limit reached'
