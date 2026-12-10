# -*- coding: utf-8
import pytest

from bastion import Service

@pytest.mark.parametrize("service,expected", [
    (
        "https://example.com/endpoint1",
        ["https://example.com/endpoint1", "https://example.com/endpoint2"]
    ),
    (
        "https://example.com/endpoint2",
        ["https://example.com/endpoint1", "https://example.com/endpoint2"]
    ),
])
def test_discover(service, expected):
    assert Service.discover(service) == expected

def test_discover_none():
    assert not Service.discover("https://example.com/none")
