from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import *
import pytest
from . import db

app = FastAPI()

@app.get("/api/edr-status/status")
async def get_edr_status():
    return {"status": "OK"}

class TestEdrStatusRouter:
    def test_edr_status_happy_path(self, app, db):
        # Given
        client = app.test_client()

        # When
        response = client.get("/api/edr-status/status")

        # Then
        assert response.status_code == 200
        assert response.json() == {"status": "OK"}

    def test_edr_status_not_found(self, app):
        # Given
        client = app.test_client()

        # When
        response = client.get("/api/edr-status/not_found")

        # Then
        assert response.status_code == 404
        assert response.json()["detail"] == "Not Found"
