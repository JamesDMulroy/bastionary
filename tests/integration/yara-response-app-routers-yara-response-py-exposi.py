import pytest
import requests
from fastapi import FastAPI
from src.main import get_app

def test_yara_response_status_code_200():
    app = get_app()
    with app.test_client() as client:
        response = client.get("/api/yara-response/status")
        assert response.status_code == 200

def test_yara_response_status_code_500():
    app = get_app()
    with app.test_client() as client:
        response = client.get("/api/yara-response/bad-status")
        assert response.status_code == 500
