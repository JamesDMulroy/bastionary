from flask import g, request, jsonify

from tests import base

# Define test data
test_url = '/api/deny-listing/status'
data = {'status': 'ok'}

class TestDenyListingFeature:
    def test_01_happy_path(self):
        with base.TestClient() as client:
            response = client.get(test_url)
            assert response.status_code == 200
            assert response.json == data

    def test_02_deny_path(self):
        with base.TestClient() as client:
            client._deny_listing = True
            response = client.get(test_url)
            assert response.status_code == 403
            assert response.json == {'error': 'Listing is not allowed'}
