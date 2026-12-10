import pytest
from datetime import datetime
from typing import Dict, List

def test_log_aggregate_happy_path():
    # create test data
    services = [
        {"name": "service1", "logs": ["2022-01-01 12:00:00", "2022-01-02 12:00:00"]},
        {"name": "service2", "logs": ["2022-01-03 12:00:00", "2022-01-04 12:00:00"]},
    ]
    expected_output = {
        "2022-01-01 12:00:00": {"service1": 1, "service2": 0},
        "2022-01-02 12:00:00": {"service1": 1, "service2": 1},
        "2022-01-03 12:00:00": {"service1": 0, "service2": 1},
        "2022-01-04 12:00:00": {"service1": 0, "service2": 1},
    }

    # run test
    logs = LOG.AGGREGATE(services)
    assert logs == expected_output

def test_log_aggregate_empty_input():
    with pytest.raises(ValueError):
        LOG.AGGREGATE([])

def test_log_aggregate_invalid_service():
    services = [
        {"name": "service1", "logs": ["2022-01-01 12:00:00"]},
        {"name": "service2", "logs": "invalid"},
    ]
    with pytest.raises(TypeError):
        LOG.AGGREGATE(services)
