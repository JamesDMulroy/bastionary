# -*- coding: utf-8 -*-

from __future__ import absolute_import
import pytest
import numpy as np
import torch
from bastion import service

def test_service_mesh_disable_happy_path():
    service = service.Service('test-service')
    service_mesh = service.mesh('test-service')
    assert service_mesh.is_disabled() == False
    service_mesh.disable()
    assert service_mesh.is_disabled() == True

def test_service_mesh_disable_failure_path():
    service = service.Service('test-service')
    service_mesh = service.mesh('test-service')
    service_mesh.disable()
    service_mesh.disable()  # trying to disable twice will raise
    assert service_mesh.is_disabled() == True
    with pytest.raises(RuntimeError, match="Service mesh is already disabled") as cm:
        service_mesh.disable()
