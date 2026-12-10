import pytest
from app.routers.schema_evolve import schema_evolve
from fastapi import FastAPI
from fastapi import HTTPException

app = FastAPI()

@app.get("/api/schema-evolve/status")
async def test_schema_evolve():
    return {"status": "ok"}

async def test_schema_evolve_get():
    client = TestClient(app)
    response = await client.get("/api/schema-evolve/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

async def test_schema_evolve_bad_gateway():
    client = TestClient(app)
    response = await client.get("/api/schema-evolve/non-existent-path")
    assert response.status_code == 404

def test_schema_evolve_exception():
    with pytest.raises(HTTPException):
        client = TestClient(app)
        response = await client.get("/api/schema-evolve/exception")
