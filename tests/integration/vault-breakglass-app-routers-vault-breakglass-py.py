import pytest

from fastapi import FastAPI
from fastapi import Request

from fastapi import status
from fastapi import responses

class TestVaultBreakglass:
    def setup(self):
        self.app = FastAPI()
        self.app.mount('static', StaticFiles(), '/static')

    def test_vault_breakglass_status_ok(self):
        client = TestClient(self.app)
        response = client.get('/api/vault-breakglass/status')
        assert response.status_code == 200
        assert response.json() == {'message': 'OK'}

    def test_vault_breakglass_status_not_implemented(self):
        client = TestClient(self.app)
        response = client.get('/api/vault-breakglass/status')
        assert response.status_code == 501
        assert response.json() == {'message': 'Not Implemented'}
