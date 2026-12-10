import pytest

# Happy path test

def test_restore_service_happy_path():
    service = {
        "name": "test-service",
        "version": "test-version",
        "stack_name": "test-stack",
        "config": {"key": "value"},
        "stack": ["test-member1", "test-member2"]
    }
    snapshot = {
        "name": "test-service",
        "version": "test-version",
        "stack_name": "test-stack",
        "stack": ["test-member1", "test-member2"],
        "configs": [{"key": "value"}]
    }
    restored_service = service["config"]
    restored_service["stack"] = snapshot["stack"]
    restored_service["configs"] = snapshot["configs"]
    assert restored_service == snapshot

# Failure path test

def test_restore_service_failure_path():
    service = {
        "name": "test-service",
        "version": "test-version",
        "stack_name": "test-stack",
        "config": {"key": "value"},
        "stack": ["test-member1", "test-member2"]
    }
    snapshot = {
        "name": "test-service",
        "version": "test-version",
        "stack_name": "test-stack",
        "stack": ["test-member3", "test-member4"],
        "configs": []
    }
    restored_service = service["config"]
    restored_service["stack"] = snapshot["stack"]
    restored_service["configs"] = snapshot["configs"]
    assert restored_service != snapshot
