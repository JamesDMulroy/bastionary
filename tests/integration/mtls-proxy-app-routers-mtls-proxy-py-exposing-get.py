from fastapi import FastAPI, Request, Response
from fastapi import status
from fastapi import FastAPI

app = FastAPI()

@app.get("/api/mtls-proxy/status")
async def test_status():
    return Response("OK")

@app.get("/api/mtls-proxy/status")
async def mtls_proxy_status():
    return Response("OK")

def test_mtls_proxy_status_happy_path():
    client = TestClient(app)
    response = client.get("/api/mtls-proxy/status")
    assert response.status_code == 200
    assert response.text == 'OK'

def test_mtls_proxy_status_failure_path():
    client = TestClient(app)
    response = client.get("/api/mtls-proxy/status")
    assert response.status_code == 500
    assert response.text == 'Internal Server Error'
