import pytest

from unittest.mock import Mock

def test_rate_limiter_success():
    class MockClient:
        def __init__(self):
            self.requests = []
            self.rate_limit = 'free'

        def send_request(self):
            self.requests.append('GET /')
            return

    client = MockClient()

    def side_effect():
        client.requests.append('GET /')
        return

    with pytest.raises(ValueError):
        side_effect()

def test_rate_limiter_fail_too_many_requests():
    client = MockClient()

    def side_effect():
        for _ in range(61):
            client.requests.append('GET /')

    with pytest.raises(ValueError):
        side_effect()
