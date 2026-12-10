import pytest
from fastapi import status
from fastapi import HTTPException

class MockAPI:
    def __init__(self):
        self.status_code = 200

    def get(self, path):
        if path == "/api/image-scan/status":
            return self._return_success()
        else:
            return HTTPException(status.HTTP_404_NOT_FOUND, "Not Found")

    def _return_success(self):
        return {"status": "success"}

def test_image_scan_status_ok(app):
    api = MockAPI()
    client = app.test_client()
    response = client.get("/api/image-scan/status")
    assert response.status_code == 200
    assert response.json() == {"status": "success"}

def test_image_scan_status_not_found(app):
    api = MockAPI()
    api.status_code = 404
    client = app.test_client()
    response = client.get("/api/image-scan/status")
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}
