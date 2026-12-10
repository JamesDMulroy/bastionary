# -*- coding: utf-8 -*-
import json
import requests
import pytest

from app import get_app
from app.utils import get_test_data

@pytest.fixture
def client():
    from flask import Flask
    app = get_app()
    return app.test_client()

def test_get_governance_metric_status():
    # Test happy path
    response = client().get('/api/governance-metric/status')
    assert response.status_code == 200
    assert response.json['status'] == 'ok'

def test_get_governance_metric_status_no_data():
    # Test failure path
    with pytest.raises(requests.exceptions.RequestError):
        client().get('/api/governance-metric/status')
