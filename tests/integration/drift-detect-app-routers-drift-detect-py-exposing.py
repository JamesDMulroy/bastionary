# -*- coding: utf-8 -*-

import json
import pytest
import requests
from app.routers.drift_detect import DriftDetect

def test_drift_detect_get_status():
    def mock_get_status():
        return {'drifted': False}
    with mock.patch('requests.get') as mock_get:
        mock_get.return_value.json.return_value = {'drifted': False}
        response = requests.get('http://localhost:5000/api/drift-detect/status')
        assert response.status_code == 200
        assert response.json()['drifted'] is False
        assert response.headers['Content-Type'] == 'application/json'
        assert response.headers['Location'] == '/api/drift-detect/status'

def test_drift_detect_get_status_failure():
    def mock_get_status():
        return {'drifted': 'fail'}
    with mock.patch('requests.get') as mock_get:
        mock_get.return_value.json.return_value = {'drifted': 'fail'}
        response = requests.get('http://localhost:5000/api/drift-detect/status')
        assert response.status_code == 500
        assert response.json()['error'] == 'Unexpected drift status'
        assert response.headers['Content-Type'] == 'application/json'
        assert response.headers['Location'] == '/api/drift-detect/status'
