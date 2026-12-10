import os
import requests
from tests.integration import HealthTestBase

class TestServiceHealth:
    def setup_method(self):
        # Set up the environment to run the health check
        self.base_url = os.environ['BASE_URL']
        self.api_key = os.environ['API_KEY']
        self.health_endpoint = self.base_url + '/health'
        self.headers = {'Content-Type': 'application/json',
                      'Authorization': f'Bearer {self.api_key}'} 

    def test_health_check(self):
        # Send a GET request to the health endpoint
        response = requests.get(self.health_endpoint, headers=self.headers)
        assert response.status_code == 200

    def test_health_check_unauthenticated(self):
        # Send a GET request to the health endpoint with no auth header
        response = requests.get(self.health_endpoint)
        assert response.status_code == 401
