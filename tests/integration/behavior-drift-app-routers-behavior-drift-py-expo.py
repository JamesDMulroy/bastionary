# -*- coding: utf-8 -*-

import os
import pytest

import numpy as np
import scipy

from bastion import app, app_config

from tests import utils

@pytest.mark.parametrize(
    'client', [
        pytest.lazy_parametrize('http', 'http://example.com'),
        pytest.lazy_parametrize('grpc', 'http://example.com:50051'),
    ],
)
def test_behavior_drift_status(http: str, capsys):
    # Set up client
    app_client = app.create_client(http, app_config.BehaviorDriftConfig())

    # Define test data
    response = app_client.get('/api/behavior-drift/status')

    # Check that the response status code is 200
    assert response.status_code == 200

    # Check that the response content is a valid JSON object
    assert response.json() == {
        'status': 'ok',
        'drifted': '0.5',
        'max_drifted': '1.0'
    }

@pytest.mark.parametrize(
    'client', [
        pytest.lazy_parametrize('http', 'http://example.com'),
        pytest.lazy_parametrize('grpc', 'http://example.com:50051'),
    ],
)
def test_behavior_drift_status_fail(http: str, capsys):
    # Set up client with invalid response data
    response = app_client.get('/api/behavior-drift/status', json={'status': 'error'})

    # Check that the response status code is 200 (not 4xx, as expected)
    assert response.status_code == 200

    # Check that the response content is a valid JSON object
    with pytest.raises(json.JSONDecodeError):
        response.json()
