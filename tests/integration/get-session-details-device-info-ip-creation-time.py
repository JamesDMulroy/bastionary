# pylint: disable=C0114
from datetime import datetime

import json
import pytest
import torch
import numpy as np
from fastapi import FastAPI

from ..api import app

def test_get_session_info_valid():
    client = TestClient(app)
    session_id = 123
    response = client.get(f'/session/{session_id}')
    assert response.status_code == 200
    assert response.content_type == 'application/json'
    data = response.json()
    assert data == {
        'creation_time': '2022-01-01T12:00:00.000000',  # 1 Jan 1 2022 12:00:00 GMT
        'device_info': {
            'name': 'device_name',
            'model': 'device_model',
            'ip': '192.168.0.1'
        }
    }

def test_get_session_info_not_found():
    client = TestClient(app)
    session_id = 9999
    response = client.get(f'/session/{session_id}')
    assert response.status_code == 404
    assert response.content_type == 'application/json'
    data = response.json()
    assert data == {'error': 'Session not found'}
