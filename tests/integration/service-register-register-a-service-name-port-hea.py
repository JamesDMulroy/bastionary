import pytest

# tests/integration/test_service_manager.py

from app.services.service_manager import ServiceManager

def test_service_manager_happy_path():
    service_manager = ServiceManager()
    service_name = 'test_service'
    service_port = 1234
    health_endpoint = '/health/endpoint'
    start_cmd = 'start'
    service_version = '1.0'
    dependencies = ['dep1', 'dep2']
    result = service_manager.register(
        service_name, service_port, health_endpoint, start_cmd, service_version, dependencies
    )
    assert result['name'] == service_name
    assert result['port'] == service_port
    assert result['health_endpoint'] == health_endpoint
    assert result['start_cmd'] == start_cmd
    assert result['version'] == service_version
    assert result['dependencies'] == dependencies

def test_service_manager_fail_path():
    service_manager = ServiceManager()
    service_name = 'test_service'
    service_port = 1234
    health_endpoint = '/health/endpoint'
    start_cmd = 'start'
    service_version = '1.0'
    dependencies = ['dep1', 'dep2']
    with pytest.raises(Exception):
        service_manager.register(
            service_name, service_port, health_endpoint, start_cmd, service_version, []
        )
