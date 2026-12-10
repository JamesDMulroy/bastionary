#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import requests
import json
from app.routers.federation import FederationStatusRouter

def test_federation_status_happy_path():
    response = requests.get('http://localhost:8000/api/federation/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'

def test_federation_status_not_found():
    response = requests.get('http://localhost:8000/api/federation/no/such/endpoint')
    assert response.status_code == 404
    assert response.json()['error'] == 'not_found'
