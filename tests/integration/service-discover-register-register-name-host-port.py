# -*- coding: us-ascii

import pytest
from app.commands.register import DiscoveryRegistry

def test_discovery_register():
    registry = DiscoveryRegistry()
    result = registry.register("foo", "localhost", 8080, {"foo": "bar"})
    assert result is not None

def test_discovery_register_already_registered():
    registry = DiscoveryRegistry()
    registry.register("foo", "localhost", 8080, {"foo": "bar"})
    with pytest.raises(Exception):
        registry.register("foo", "localhost", 8080, {"foo": "bar"})
