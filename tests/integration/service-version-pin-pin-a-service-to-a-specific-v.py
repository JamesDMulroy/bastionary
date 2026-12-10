import pytest

from test_base import base

class TestServiceVersionPin:
    def test_service_version_pin_happy_path(self):
        service = base.Service('http://localhost:3000')
        service.version_pin = 'v1'
        service.version = 'v1'
        assert service.version == 'v1'

    def test_service_version_pin_not_string_fails(self):
        service = base.Service('http://localhost:3000')
        service.version_pin = 12345  # int instead of string
        with pytest.warns.Warning:
            service.version = 'v2'
