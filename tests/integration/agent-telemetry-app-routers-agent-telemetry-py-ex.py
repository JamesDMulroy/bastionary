# test_agent_telemetry.py

from fastapi import FastAPI
from fastapi.testclient import Client

app = FastAPI()

@app.get("/api/agent-telemetry/status")
async def get_status():
    return {"status": "ok"}

client = Client(app)

def test_happy_path():
    r = client.get("/api/agent-telemetry/status")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}

def test_fail_path():
    r = client.get("/api/agent-telemetry/non-existent-endpoint")
    assert r.status_code == 404
    assert r.json() == {"error": "Not Found"}
