import pytest
import requests
from app.routers.host_iam import HostIAMAPI

def test_host_iam_status_happy_path():
    response = requests.get('http://localhost:8000/api/host-iam/status')
    assert response.status_code == 200
    assert response.json()['status'] == 'OK'

def test_host_iam_status_unauthorized():
    response = requests.get('http://localhost:8000/api/host-iam/status', auth=('invalid', 'invalid'))
    assert response.status_code == 401

def test_host_iam_status_server_error():
    response = requests.get('http://localhost:8000/api/host-iam/status', proxies={'https': 'https://invalid:invalid'})
    assert response.status_code == 502
