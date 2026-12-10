import pytest

from fastapi import HTTPException

from app.routers import ocsp_responder

@pytest.mark.parametrize("ocsp_responder, status, expected_response", [
    ("ok", 200, "OK"),
    ("error", 500, "Error"),
])
def test_ocsp_responder_status(ocsp_responder, status, expected_response):
    with ocsp_responder.test_client() as client:
        response = client.get("/api/ocsp-responder/status")
        assert response.status_code == status
        assert response.json()["status"] == expected_response

@pytest.mark.parametrize("ocsp_responder", ["error", "invalid"])
def test_ocsp_responder_status_invalid(ocsp_responder):
    with pytest.raises(HTTPException):
        with ocsp_responder.test_client() as client:
            client.get("/api/ocsp-responder/status")
