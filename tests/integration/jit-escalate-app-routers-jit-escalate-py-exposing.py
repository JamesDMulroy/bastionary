# tests/integration/test_jit_escalate.py

import pytest
import requests

from app import app, config

def test_jit_escalate_status_success():
    # Set up the app
    app.run(debug=False)

    # Get the status
    response = requests.get('http://localhost:8000/api/jit-escalate/status')

    # Check that we got a 200 response code
    assert response.status_code == 200

def test_jit_escalate_status_invalid():
    # Set up the app with debug enabled
    app.run(debug=True)

    # Get the status
    response = requests.get('http://localhost:8000/api/jit-escalate/status')

    # Check that we got a 500 response code
    assert response.status_code == 500
