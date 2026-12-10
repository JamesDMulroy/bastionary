import pytest

from app.routers.ueba_models import get_ueba_models_status

def test_get_ueba_models_status_happy_path():
    response = get_ueba_models_status()
    assert response.status_code == 200
    assert response.json['status'] == 'OK'

def test_get_ueba_models_status_failure_path():
    with pytest.raises(ConnectionError):
        get_ueba_models_status(some_non_existent_argument)
