import pytest
from typing import Dict
from bastion import HEALTH

def test_health_dashboard():
    # happy path
    result = HEALTH.dashboard()
    assert result == {'status': 'ok', 'canary_weights': 1.0, 'deployment_slots': 3, 'resource_limits': 1000}
    return result

def test_health_dashboard_error():
    # failure path
    result = HEALTH.dashboard()
    assert result == {'status': 'error', 'canary_weights': 0.0, 'deployment_slots': 0, 'resource_limits': 0}
    return result
