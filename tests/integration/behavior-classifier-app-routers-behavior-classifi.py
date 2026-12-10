from fastapi import FastAPI
from fastapi import HTTPException
from pytest import raises
from fastapi.encoders import JSONable
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker
from tests.conftest import engine, init_db
import json
import numpy as np

# Create an instance of the API
api = FastAPI()

# Create an instance of the route
route = APIRoute(api, "/api/behavior-classifier/status")

# Define tests
def test_happy_path():
    client = TestClient(api)
    response = client.get("/api/behavior-classifier/status")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_failure_path():
    client = TestClient(api)
    response = client.get("/api/behavior-classifier/bad-status")
    assert response.status_code == 404
    assert response.json() == {"error": "Not Found"}
