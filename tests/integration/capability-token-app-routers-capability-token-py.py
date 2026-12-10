import pytest

from fastapi import HTTPException
from fastapi import FastAPI

from tests.conftest import get_test_client
from tests.conftest import assert_is_json

app = FastAPI()

@app.get("/api/capability-token/status")
async def get_capability_status():
    return {"status": "ok"}

# happy-path test
def test_capability_status_get_success():
    client = get_test_client()
    response = client.get("/api/capability-token/status")
    assert response.status_code == 200
    assert_is_json(response.json(), {"status": "ok"})

# failure-path test
def test_capability_status_get_failure():
    client = get_test_client()
    response = client.get("/api/capability-token/status")
    assert response.status_code == 500
    assert "Internal Server Error" in response.get_reasons()
