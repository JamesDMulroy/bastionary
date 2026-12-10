"""tests/integration/test_services_auth.py"""
import pytest
from app import services, models
from tests.integration import utils

@pytest.fixture
def user():
    return services.auth.User.create(username="test_user", email="test_user@example.com", password="test_password")

@pytest.fixture
def auth_service():
    return services.auth.Auth()

def test_auth_update_password_success(user, auth_service):
    new_password = "new_test_password"
    user_id = user.id
    response = auth_service.update_password(user_id, new_password)
    assert response.status_code == 200
    assert user.get_password() == new_password

def test_auth_update_password_failure(auth_service):
    user_id = 1234
    new_password = "new_test_password"
    response = auth_service.update_password(user_id, new_password)
    assert response.status_code == 404
    assert "User not found" in response.text
