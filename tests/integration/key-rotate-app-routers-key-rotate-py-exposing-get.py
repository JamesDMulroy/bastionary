import pytest

import requests
from app import routers

class TestKeyRotateAPI:
    @pytest.mark.parametrize('status_code, content, headers', [
        (200, '', {
            'X-RateLimit-Limit': '100',
            'X-RateLimit-Remaining': '99'
        }),
        (503, '', {
            'Retry-After': '3600'
        })
    ])
    def test_get_key_rotate_status(self, status_code, content, headers):
        response = requests.get('http://example.com/api/key-rotate/status')
        assert response.status_code == status_code
        assert response.headers == headers
        assert response.text == content
