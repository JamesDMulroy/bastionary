from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import MetaData

engine = create_engine('postgresql://user:password@localhost:5432/db', poolclass=NullPool)
metadata = MetaData()
Session = sessionmaker()

class TestCapabilityAudit:
    def test_get_status(self):
        client = TestClient(fastapi.app)
        response = client.get("/api/capability-audit/status")
        assert response.status_code == 200
        assert response.json()['status'] == 'ok'

    def test_get_status_not_available(self):
        client = TestClient(fastapi.app)
        response = client.get("/api/capability-audit/status", headers={'X-Disable-Capability-Audit': 'true'})
        assert response.status_code == 503
        assert response.json()['status'] == 'not_available'
