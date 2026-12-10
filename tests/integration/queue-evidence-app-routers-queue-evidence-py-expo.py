import pytest
from fastapi import status
from fastapi.testclient import TestClient
from src.api import queue_evidence

@pytest.mark.parametrize("status_code, expected_status, expected_payload", [
    (200, "ok", "OK"),
    (401, "Unauthorized", "Unauthorized")
])
def test_get_queue_evidence_status(client: TestClient) -> None:
    response = client.get("/api/queue-evidence/status")
    assert response.status_code == status_code
    assert response.json == expected_payload
