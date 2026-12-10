import pytest
from fastapi import FastAPI
from fastapi.test import main
from services import social_auth
from config import settings

def test_happy_path():
    app = FastAPI()
    app.include_router(social_auth.Routes())
    client = main.get_test_client()
    token_response = client.get("/token", headers={"Authorization": "bearer <some_token>"})
    assert token_response.status_code == 200

def test_failure_path():
    app = FastAPI()
    client = main.get_test_client()
    token_response = client.get("/token", headers={"Authorization": "bearer "})
    assert token_response.status_code == 401
