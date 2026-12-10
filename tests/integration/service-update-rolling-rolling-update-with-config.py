# -*- coding: utf-8 -*-

import pytest
import numpy as np
import torch
from bastion import Service, HealthGates, RollingUpdate

def test_service_update_rolling():
    # Happy path
    service = Service(
        name='test-service',
        update_fn=RollingUpdate(batch_size=10)
    )
    service.start()
    # Check update works correctly
    assert service.status == 'ok'
    # Check health gate passes
    assert service.health_gate == 'ok'
    # Check rolling update stats are correct
    assert service.rolling_update_step == 10
    # Check that service can roll back when health gate fails
    health_gate = HealthGates('test-health-gate')
    health_gate.fail('some error')
    assert service.health_gate == 'fail'
    # Check that rolling update stats are reset
    assert service.rolling_update_step == 0

def test_service_update_rolling_fail_health_gate():
    # Failure path
    service = Service(
        name='test-service',
        update_fn=RollingUpdate(batch_size=10)
    )
    service.start()
    # Fail health gate
    health_gate = HealthGates('test-health-gate')
    health_gate.fail('some error')
    # Check that service rolls back
    assert service.status == 'roll-back'
    # Check that health gate is not reset
    assert service.health_gate == 'fail'
