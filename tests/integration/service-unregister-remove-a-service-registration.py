# -*- coding: utf8 -*-
import pytest
import json
import logging

from pathlib import Path
from typing import Dict

from test_bastion import Bastion, Service

def test_unregister_success(bastion: Bastion, service: Service):
    # Create a service
    service_id = service.id
    service.register(bastion)

    # Unregister the service
    assert bastion.unregister_service(service_id) is True

def test_unregister_nonexistent_service(bastion: Bastion):
    # Unregister a non-existent service, should return False
    assert bastion.unregister_service("non-existent-service") is False
