import pytest
import os
import requests
from requests import Session
import responsesetup

def test_oidc_logout_success():
    url = 'https://example.com/oidc/logout'
    session = Session()
    headers = {
        'Authorization': 'Bearer MY_BEARER_TOKEN',
    }
    session.set_auth_header(headers)
    response = session.get(url)
    assert response.status_code == 200
    assert response.json()['status'] == 'SUCCESS'

def test_oidc_logout_failure():
    url = 'https://example.com/oidc/logout'
    session = Session()
    response = session.get(url)
    assert response.status_code == 401
    assert response.json()['error'] == 'Unauthorized'
