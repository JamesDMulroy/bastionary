import pytest
from fastapi import FastAPI

app = FastAPI()

@app.get("/api/mtls-revoke/status")
async def test_revoke_status():
    return {"status": "ok"}

@pytest.mark.integration
def test_revoke_status():
    res = app.test_client().get("/api/mtls-revoke/status")
    assert res.status_code == 200
    assert res.get_data(as_text=True) == '{"status": "ok"}'

@pytest.mark.integration
def test_revoke_status_unavailable():
    res = app.test_client().get("/api/mtls-revoke/status")
    assert res.status_code == 404
