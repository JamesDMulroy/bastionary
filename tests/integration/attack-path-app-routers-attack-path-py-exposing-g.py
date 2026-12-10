import pytest
import requests

from app.routers import attack_path

class TestAttackPath:
    def test_attack_path_status_success(self):
        response = requests.get('http://localhost:5000/api/attack-path/status')
        assert response.status_code == 200

    def test_attack_path_status_failure(self):
        response = requests.get('http://localhost:5000/api/attack-path/invalid')
        assert response.status_code == 404
