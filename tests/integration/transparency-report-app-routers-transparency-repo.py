import pytest
import requests
import numpy as np

class TestTransparencyReport:
    def test_success_status_transparency_report(self):
        response = requests.get('http://localhost:8001/app/routers/transparency-report/status')
        assert response.status_code == 200
        data = np.array_equal(response.json()['status'], 'ok') and response.json()['data']

    def test_transparency_report_not_found(self):
        response = requests.get('http://non-existent-host/app/routers/transparency-report/status')
        assert response.status_code == 404
