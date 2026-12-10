import pytest
import requests
import json
from app.routers.replay_attack_audit import ReplayAttackAuditRouter

class TestReplayAttackAudit:
    def test_get_replay_attack_audit_status(self):
        url = '/api/replay-attack-audit/status'
        response = requests.get(url)
        assert response.status_code == 200
        assert response.headers['Content-Type'] == 'application/json'

        response_data = json.loads(response.text)
        assert response_data['status'] == 'ok'
        assert response_data['message'] == 'replay attack audit status is ok'

    def test_get_replay_attack_audit_status_unauthorized(self):
        url = '/api/replay-attack-audit/status'
        response = requests.get(url, headers={'Authorization': 'Bearer invalid-token'})
        assert response.status_code == 401
        assert response.headers['Content-Type'] == 'application/json'

        response_data = json.loads(response.text)
        assert response_data['error'] == 'Unauthorized'
