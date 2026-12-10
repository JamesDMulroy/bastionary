import pytest
from app.services.impersonation_service import ImpersonationService

def test_impersonation_service_happy_path():
    # Arrange
    app = None  # dummy application instance
    admin = None  # dummy admin user

    # Act
    service = ImpersonationService(app, admin)
    response = service.read()

    # Assert
    assert response == "impersonated read"

def test_impersonation_service_failure_path():
    # Arrange
    app = None  # dummy application instance
    user = None  # dummy non-admin user

    # Act
    service = ImpersonationService(app, user)
    response = service.read()

    # Assert
    assert response is None
