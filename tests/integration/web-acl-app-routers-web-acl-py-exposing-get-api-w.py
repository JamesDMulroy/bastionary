# pytest -s tests/test_web_acl.py

import pytest
import requests
import numpy as np
import web_acl

def test_web_acl_status():
    res = requests.get('http://localhost:5000/api/web-acl/status')
    assert res.status_code == 200

def test_web_acl_status_500():
    res = requests.get('http://localhost:5000/api/web-acl/status')
    assert res.status_code == 500
    assert 'internal_server_error' in res.text
