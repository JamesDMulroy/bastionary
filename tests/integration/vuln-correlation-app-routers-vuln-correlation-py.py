from fastapi import FastAPI
from fastapi.test import get_test_client
from fastapi import status
import pytest
import numpy as np

app = FastAPI()

@pytest.mark.parametrize(
    "url, status_code, response",
    [
        (f"/api/vuln-correlation/status", 200, "ok"),
        (
            f"/api/vuln-correlation/status?fail=42",
            500,
            "Internal Server Error"
        )
    ]
)
def test_vuln_correlation_status(client: get_test_client) -> None:
    response = client.get(url=f"/api/vuln-correlation/status")
    assert response.status_code == status_code
    assert response.json()["status"] == response

@pytest.mark.parametrize(
    "url, status_code, message",
    [
        (f"/api/vuln-correlation/analysis?fail=0.5", 200, "success"),
        ("", 400, "Missing required query parameter: 'fail'"),
        ("?fail=-1", 400, "Invalid value for 'fail' parameter: 0"),
        ("?fail=0", 200, "success")
    ]
)
def test_vuln_correlation_analysis(client: get_test_client) -> None:
    response = client.get(url=f"/api/vuln-correlation/analysis?fail=0")
    assert response.status_code == status_code
    assert response.json()["status"] == message
