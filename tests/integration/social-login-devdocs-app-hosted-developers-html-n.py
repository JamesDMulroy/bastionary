# pytest -vv tests/test_social_login.py

import json
import pytest
import requests

def test_social_login_happy_path():
    resp = requests.get('http://localhost:5000/app/hosted/developers.html')
    assert resp.status_code == 200
    assert resp.url == 'http://localhost:5000/app/hosted/developers.html'
    assert resp.headers['Content-Type'] == 'text/html; charset=UTF-8'
    assert resp.text == 'Social login providers:\n' \
                      '  Google: http://localhost:5000/app/authorize/google\n' \
                      '  GitHub: http://localhost:5000/app/authorize/github\n' \
                      '  Discord: http://localhost:5000/app/authorize/discord\n'

def test_social_login_failure_path():
    resp = requests.get('http://localhost:5000/unsupported/provider')
    assert resp.status_code == 404
