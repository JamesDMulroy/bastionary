# This is the integration test for audit_chainlink.py

import json
import pytest
import requests
import app

class TestAuditChainLink:
    def test_audit_chainlink_status(self):
        response = requests.get('http://localhost:5000/api/audit-chainlink/status')
        assert response.status_code == 200
        assert response.json() == {'status': 'ok'}

    def test_audit_chainlink_status_nonexistent_server(self):
        response = requests.get('http://nonexistent:5000/api/audit-chainlink/status')
        assert response.status_code == 502
