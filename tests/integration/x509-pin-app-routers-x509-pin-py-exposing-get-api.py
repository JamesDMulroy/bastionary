import pytest
import requests
import json

class TestX509PinStatusAPI:
    def test_get_x509_pin_status_happy_path(self):
        response = requests.get('http://127.0.0.1:8000/api/x509-pin/status')
        assert response.status_code == 200

    def test_get_x509_pin_status_unauthenticated(self):
        response = requests.get('http://127.0.0.1:8000/api/x509-pin/status', auth=('invalid_user', 'invalid_password'))
        assert response.status_code == 401
