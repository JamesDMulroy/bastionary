# -*- coding: utf-8 -*-

import pytest
import requests
from app.routers import e_discovery

def test_e_discovery_success():
    response = requests.get('http://localhost:8000/api/e-discovery/status')
    assert response.status_code == 200

def test_e_discovery_failure():
    response = requests.get('http://localhost:8000/api/e-discovery/fail')
    assert response.status_code == 404
