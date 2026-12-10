import pytest

from app.routers import network_zero_trust

@pytest.mark.parametrize("status_code, expected_response", [
    (200, '{"status": "ok"}'),
    (500, '{"error": "internal error"}')
])
def test_network_zero_trust_status_endpoint(status_code, expected_response):
    response = network_zero_trust.status_endpoint()
    assert response.status_code == status_code
    assert response.json() == expected_response
