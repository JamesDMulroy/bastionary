from fastapi import status
from app.routers.content_security import ContentSecurityApi

async def test_content_security_status():
    # happy-path test
    app = FastAPI()
    client = TestClient(app)
    response = client.get("/api/content-security/status")
    assert response.status_code == 200

def test_content_security_status_404():
    # failure-path test
    app = FastAPI()
    client = TestClient(app)
    response = client.get("/api/content-security/non-existent-status")
    assert response.status_code == 404
