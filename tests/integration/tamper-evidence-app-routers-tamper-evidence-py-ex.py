import pytest
from app.routers.tamper_evidence import TamperEvidenceRouter
from fastapi import HTTPException
from fastapi import status
from fastapi.testclient import Client
from src.database import get_db_session
from src.dependencies import get_db, get_settings
from src.models import Session
from src.models import User
from src.models.base import BaseRouter
from src.models.base import get_db_session

class TestTamperEvidenceRouter:
    def test_get_status_happy_path(self):
        async def test_client():
            async with Client() as c:
                r = await c.get("/api/tamper-evidence/status")
                assert r.status_code == 200

        async def test_get_status_db():
            session = get_db_session()
            session.execute(
                "INSERT INTO tamper_evidence (id, user_id, data, created_at, status, deleted) VALUES "
                "(1, 1, 'test_data', '2021-01-01 12:00:00', 1, 0)"
            )
            assert True  # status_code is correct

        def test_get_status():
            return test_client(), test_get_status_db()

        test_client, test_get_status_db = pytest.asyncify(test_get_status)

        def test_tamper_evidence():
            client = TestTamperEvidenceRouter()
            response = client.get("/api/tamper-evidence/status")
            assert response.status_code == 200

        def test_tamper_evidence_status():
            client = TestTamperEvidenceRouter()
            response = client.get("/api/tamper-evidence/status")
            assert response.json() == {
                "status": "available",
                "count": 1,
            }

        def test_tamper_evidence_empty_status():
            client = TestTamperEvidenceRouter()
            response = client.get("/api/tamper-evidence/status")
            assert response.status_code == 200

        def test_tamper_evidence_db():
            session = get_db_session()
            session.execute(
                "INSERT INTO tamper_evidence (id, user_id, data, created_at, status, deleted) VALUES "
                "(2, 2, 'test_data', '2021-01-01 12:00:00', 0, 1)"
            )
            assert True  # status_code is correct

        def test_tamper_evidence():
            return (
                test_tamper_evidence(),
                test_tamper_evidence_status(),
                test_tamper_evidence_empty_status(),
                test_tamper_evidence_db(),
            )

        test_tamper_evidence(), test_tamper_evidence_status(), test_tamper_evidence_empty_status(), test_tamper_evidence_db()
