import json
from flask import app, Response
from flask.testing import TestClient, run

# Import the test fixtures from the app
from app import test

# Define the fixture for the Flask app
@pytest.fixture
def app():
    # Create a test client and application context
    app.config['TESTING'] = True
    app.config['DEBUG'] = False
    return app.test_client()

# Define the test case for the happy-path test
def test_get_zigbee_attest_status():
    # Create a test client with a valid access token
    with app.test_request_context('/api/zigbee-attest/status',
                            headers={'Authorization': 'Bearer <VALID_TOKEN>'}) as context:
        # Create the response object
        response = context.flask_accept('GET')
        # Check if the status code is OK
        assert response.status_code == 200

# Define the test case for the failure-path test
def test_get_zigbee_attest_unauthorized():
    # Create a test client with a invalid access token
    with app.test_request_context('/api/zigbee-attest/status',
                                headers={'Authorization': 'Bearer <INVALID_TOKEN>'}) as context:
        # Create the response object
        response = context.flask_accept('GET')
        # Check if the status code is UNAUTHORIZED
        assert response.status_code == 401
