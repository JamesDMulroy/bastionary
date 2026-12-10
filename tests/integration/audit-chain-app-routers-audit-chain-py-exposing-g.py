import pytest
import requests
from app import app

class TestAuditChainStatusAPI:
    def test_audit_chain_status_happy_path(self, client):
        response = client.get('/api/audit-chain/status')
        assert response.status_code == 200
        assert response.json == {
            'status': 'ok'
        }
    
    def test_audit_chain_status_unauthorized(self, client):
        response = client.get('/api/audit-chain/status', headers={'Authorization': 'Bearer invalid'})
        assert response.status_code == 401
        assert response.json == {
            'error': 'invalid token'
        }
