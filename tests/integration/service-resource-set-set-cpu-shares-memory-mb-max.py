from typing import List

from testsuite import (
    util,
    integration,
    target_steps,
    target,
)

def test_set_service_resources(capsys):
    # Set 2 CPU shares and 1024 memory_mb and 1024 open files for service
    # Test that it is set on the service
    assert target_steps.set_service_resources(service="default", cpu_shares=2, memory_mb=1024, open_files=1024)

    # Get service resources to check that they were updated
    service_resources = integration.get_service_resources(service="default")

    assert service_resources.cpu_shares == 2
    assert service_resources.memory_mb == 1024
    assert service_resources.max_open_files == 1024

def test_set_service_resources_fails_if_service_does_not_exist(capsys):
    # Attempt to set 2 CPU shares and 1024 memory and 1024 open files for non-existent service
    # This test should fail as service does not exist
    try:
        integration.get_service_resources(service="non_existent_service")
        assert False  # Should not reach this point
    except Exception as e:
        assert "Service 'non_existent_service' not found" in str(e)

    # Set 2 CPU shares and 1024 memory and 1024 open files for non_existent_service
    # This should also fail
    try:
        target_steps.set_service_resources(service="non_existent_service", cpu_shares=2, memory_mb=1024, open_files=1024)
        assert False  # Should not reach this point
    except Exception as e:
        assert "Service 'non_existent_service' not found" in str(e)
