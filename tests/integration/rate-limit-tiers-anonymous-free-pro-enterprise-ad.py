# -*- coding: utf-8 -*-

import pytest
import time
from app.middleware.rate_limiter import RateLimiter

def test_rate_limiter_anonymous():
    # Create a rate limiter with no rate limit
    rl = RateLimiter(0, 0, 'anonymous')
    assert rl.is_allowed() == True

def test_rate_limiter_exceeds_limit():
    # Create a rate limiter with rate limit
    rl = RateLimiter(1, 2, 'free')
    # Simulate 3 requests in a row
    for _ in range(3):
        rl.allow()
        time.sleep(1)  # Simulate a short time interval between requests
    assert not rl.is_allowed()
