#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
import os
import requests
from pathlib import Path
from urllib.parse import urlparse

def test_runtime_evidence_get_status():
    url = "http://localhost:8000/api/runtime-evidence/status"
    response = requests.get(url)
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'ok'

def test_runtime_evidence_invalid_status():
    url = "http://localhost:8000/api/runtime-evidence/status"
    response = requests.get(url)
    assert response.status_code == 500
    with pytest.raises(requests.RequestException):
        response.json()
