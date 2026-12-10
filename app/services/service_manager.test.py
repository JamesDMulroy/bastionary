#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from service_manager import ServiceManager

@pytest.mark.parametrize("service_id, expected_response", [
    ("123", {
        "status": "online",
        "health": "good",
        "services": ["http", "database", "storage"]
    }),
    ("456", {
        "status": "offlined",
        "health": "bad",
        "services": []
    })
])
def test_get_service_status(service_id, expected_response):
    manager = ServiceManager()
    status = manager.get_service_status(service_id)
    assert status == expected_response

@pytest.mark.parametrize("service_id, expected_service", [
    ("123", "http"),
    ("456", "offlined")
])
def test_get_service_name(service_id, expected_service):
    manager = ServiceManager()
    service_name = manager.get_service_name(service_id)
    assert service_name == expected_service

@pytest.mark.parametrize("service_id, expected_health", [
    ("123", "good"),
    ("456", "bad")
])
def test_get_service_health(service_id, expected_health):
    manager = ServiceManager()
    service_health = manager.get_service_health(service_id)
    assert service_health == expected_health
