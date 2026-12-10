# -*- coding: utf-8
"""
tests/integration/host_compliance_score.py
"""
import pytest
import requests
from app.routers.host_compliance_score import HostComplianceScoreHandler

@pytest.mark.parametrize("status_code, expected_response, expected_status",
                    [(200, 'OK', 'Compliance is 100%'),
                     (400, 'Invalid request', 'Invalid request')])
def test_host_compliance_score(status_code, expected_response, expected_status):
    response = requests.get('http://localhost:8000/api/host-compliance-score/status')
    assert response.status_code == status_code
    assert response.text == expected_response
    assert response.json()['status'] == expected_status
