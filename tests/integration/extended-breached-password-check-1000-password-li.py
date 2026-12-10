import unittest

def test_breached_password():
    # Happy-path test
    import app.commands.definitions as definitions
    import requests

    url = 'http://localhost:8000'
    response = requests.get(f'{url}/breached_password')
    assert response.status_code == 200
    assert response.json() == {'status': 'success', 'message': 'breached_password: True'}

    # Failure-path test
    response = requests.get(f'{url}/breached_password')
    assert response.status_code == 500
    assert 'error' in response.json()['message']
