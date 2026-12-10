import pytest
from app.routers import posture_drift

@pytest.mark.integration
@pytest.mark.parametrize("status_code", [200, 500])
def test_get_posture_drift_status(status_code):
    response = posture_drift.status()
    assert response.status_code == status_code

@pytest.mark.integration
@pytest.mark.parametrize("data", [
    {"key1": "value1", "key2": "value2"}
])
def test_get_posture_drift_status_invalid_data(data):
    response = posture_drift.status()
    assert response.status_code == 500

def test_posture_drift_status_url():
    response = requests.get("/api/posture-drift/status")
    assert response.status_code == 200
