import pytest
import requests
from app import services
from app import commands

def test_rest_endpoints():
    # happy path test
    response = requests.get('http://localhost:8000/endpoint/')
    assert response.status_code == 200

    # failure path test
    response = requests.get('http://localhost:8000/endpoint/that_doesnt_exist')
    assert response.status_code == 404
