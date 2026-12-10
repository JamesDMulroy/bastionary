from __future__ import absolute_import, division, print_function, unicode_literals
import pytest
from app.middleware import rate_limiter

def test_rate_limiter_throttles_request():
    # happy path
    limiter = rate_limiter.RateLimiter()
    assert limiter.check(1) == True

def test_rate_limiter_fails_throttles_request():
    # failure path
    limiter = rate_limiter.RateLimiter()
    assert limiter.check(2) == False
