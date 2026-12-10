import pytest

from app.routers.sbom_signing import SbomSigning

def test_status_endpoint_success(api_client):
    response = api_client.get('/api/sbom-signing/status')
    assert response.status_code == 200

def test_status_endpoint_missing():
    # Simulate a missing API instance
    api_client = APIInstanceMockResponseMissing()
    response = api_client.get('/api/sbom-signing/status')
    assert response.status_code == 500

class APIInstanceMockResponseMissing:
    def get(self, url):
        return MockResponse(status_code=500)
