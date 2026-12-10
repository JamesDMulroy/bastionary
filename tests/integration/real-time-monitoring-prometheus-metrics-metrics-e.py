# test_metrics.py
import pytest
from main import app

def test_metrics():
    with app.test_client() as client:
        # Send a GET request to /metrics
        response = client.get('/metrics')

        # Check that the response is 200 OK
        assert response.status_code == 200

        # Parse the response as JSON
        metrics_json = response.get_data()

        # Check that the metrics are correct
        assert 'request_count' in metrics_json
        assert 'request_duration' in metrics_json

def test_metrics_error():
    with app.test_client() as client:
        # Send a bad request to /metrics
        response = client.get('/metrics', headers={'X-Malformed-Request': '1'})

        # Check that the response is 400 Bad Request
        assert response.status_code == 400
