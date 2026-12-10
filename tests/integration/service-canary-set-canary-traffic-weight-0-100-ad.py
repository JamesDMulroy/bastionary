# test_set_canary_traffic_weight.py

import pytest
from app.middleware.rate_limiter import RateLimiter

def test_set_canary_traffic_weight():
    rl = RateLimiter()

    rl.set_canary_traffic_weight(50)
    assert rl.canary_traffic_weight == 50

    with pytest.raises(Exception):
        rl.set_canary_traffic_weight(101)

def test_rate_limiter_set_traffic_weight_below_zero():
    rl = RateLimiter()
    with pytest.raises(Exception):
        rl.set_canary_traffic_weight(-1)
