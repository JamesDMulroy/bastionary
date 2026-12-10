# test_enterprise_connections.py
import pytest
from routers.enterprise_connections import EnterpriseConnectionsService
from services.enterprise_connections import EnterpriseConnectionsService

def test_create_enterprise_connection_success():
    e = EnterpriseConnectionsService()
    e.create_connection("test_connection", "http://localhost:8080", "123456")
    assert e.get_connection("test_connection") is not None

def test_create_enterprise_connection_failure():
    e = EnterpriseConnectionsService()
    with pytest.raises(Exception):
        e.create_connection("invalid_connection", "invalid_url", "123456")
        assert e.get_connection("invalid_connection") is None
