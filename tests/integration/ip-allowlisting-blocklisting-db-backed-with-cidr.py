from typing import Dict

import pytest
from bastion.middleware.rate_limiter import RateLimiter

class TestRateLimiter:
    def test_rate_limiter_happy_path(self):
        limiter = RateLimiter(db_host='localhost', db_port=5432, db_user='rate_limiter_user', db_password='rate_limiter_password')
        ip_addr = '192.168.1.1'
        limiter.allow(ip_addr)
        assert limiter._check_ip(ip_addr) == True

    def test_rate_limiter_invalid_ip(self):
        limiter = RateLimiter(db_host='localhost', db_port=5432, db_user='rate_limiter_user', db_password='rate_limiter_password')
        ip_addr = '256.1.1.1'  # invalid IP
        with pytest.raises(Exception):
            limiter.allow(ip_addr)
        with pytest.raises(Exception):
            limiter._check_ip(ip_addr)
