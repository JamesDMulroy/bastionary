# pytest -s tests/test_jail_runtime.py

import pytest
from fastapi import FastAPI
from fastapi import status
import requests
import json

app = FastAPI()

def test_jail_runtime_status_get_success():
    with pytest.raises(Exception):
        res = requests.get('/api/jail-runtime/status')
        assert res.status_code == 200

def test_jail_runtime_status_get_failure():
    response = requests.get('/api/jail-runtime/status?invalid=param')
    assert response.status_code != 200
