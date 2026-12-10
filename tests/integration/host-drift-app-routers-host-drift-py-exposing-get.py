import pytest
from app.routers.host_drift import HostDriftAPI

def test_status_happy_path(api_client):
    response = api_client.get('/api/host-drift/status')
    assert response.status_code == 200
    assert response.json['status'] == 'ok'

def test_status_unavailable(api_client):
    response = api_client.get('/api/host-drift/status')
    assert response.status_code == 500
    assert response.json['status'] == 'unavailable'
