import pytest

from fastapi import FastAPI

def test_get_all_commands():
    # Arrange
    app = FastAPI()
    client = TestClient(app)
    # Act
    response = client.get('/api/v1/commands')
    # Assert
    assert response.status_code == 200
    assert response.json() == [
        {
            'command': 'start',
            'description': 'Start the service',
            'schema': {
                'type': 'object',
                'properties': {
                    'port': {
                        'type': 'integer'
                    }
                }
            }
        }
    ]

def test_get_all_commands_not_implemented():
    # Arrange
    app = FastAPI()
    client = TestClient(app)
    # Act
    response = client.get('/api/v1/commands', headers={'Accept': 'application/json'})
    # Assert
    assert response.status_code == 501
    assert response.json() == {
        'detail': 'Not Implemented'
    }
