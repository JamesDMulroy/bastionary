from fastapi import FastAPI
import pytest
import responses
from app.routers import egress_audit as egress_audit
from fastapi import status

app = FastAPI()
test_data = {"status": 0}

@pytest.fixture
def client():
    server = app.test_client()
    server.test_client().app.state = test_data
    return server.test_client()

def test_100_status_success(client):
    response = client.get("/api/egress-audit/status")
    assert response.status_code == 200

def test_400_status_failure(client):
    client.get("/api/egress-audit/status")
    assert True == False # 500 Internal Server Error
