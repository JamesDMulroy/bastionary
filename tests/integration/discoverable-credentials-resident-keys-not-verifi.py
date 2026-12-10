from fastapi import main
import pytest

def test_discoverable_credentials():
    # Arrange
    app = main.get_app()
    client = test_client(app)
    response = client.get("/credentials")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"credentials": ["user1", "user2"]}

def test_discoverable_credentials_with_errors():
    # Arrange
    app = main.get_app({"SECRET_KEY": "wrong-secret-key"})
    client = test_client(app)
    response = client.get("/credentials")

    # Assert
    assert response.status_code == 500
    assert "Internal Server Error" in response.json()["error"]
