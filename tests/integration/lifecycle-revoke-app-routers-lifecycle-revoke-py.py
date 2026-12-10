# import pytest
import numpy as np
import requests
import urllib.parse

def test_lifecycle_revoke_status_happy_path():
    response = requests.get('http://localhost:8000/api/lifecycle-revoke/status')
    assert response.status_code == 200

def test_lifecycle_revoke_status_failure_path():
    response = requests.get('http://localhost:8000/api/lifecycle-revoke/status')
    assert response.status_code == 500
