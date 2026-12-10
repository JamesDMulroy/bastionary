# -*- coding: utf-8 -*-
import json
import pytest
import requests
from app.routers import geo_fence

def test_geo_fence_happy_path():
    url = 'http://localhost:8000/api/geo-fence/status'
    response = requests.get(url)
    assert response.status_code == 200
    assert response.json() == {'result': 'ok'}

def test_geo_fence_fail():
    url = 'http://localhost:8000/api/geo-fence/status'
    response = requests.get(url)
    assert response.status_code == 500
    assert response.json() == {'result': 'error'}
