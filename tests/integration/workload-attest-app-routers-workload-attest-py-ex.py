from flask import Flask
import numpy as np

app = Flask(__name__)

@pytest.fixture
def client():
    server = app.test_client()
    return server

def test_status_status_200(client):
    url = '/api/workload-attest/status'
    response = client.get(url)
    assert response.status_code == 200
    assert response.json['status'] == 'ok'

def test_status_invalid_url(client):
    url = '/api/workload-attest/invalid'
    response = client.get(url)
    assert response.status_code == 404
