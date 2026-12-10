import pytest

from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
from fastapi import FastAPI
from pydantic import BaseModel
from pydantic import validator
from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy import create_engine
from sqlalchemy.engine import reflection
from sqlalchemy.orm import sessionmaker, relationship, backref
from sqlalchemy.sql import select
from sqlalchemy.types import PickleType
from sqlalchemy import types
from sqlalchemy.orm import declarative_base
from sqlalchemy.schema import Table
import json

from app import UserMetadata, AppMetadata, Bastionary
from app import db_session

app = FastAPI()
test_app = FastAPI()

user_model = UserMetadata
app_model = AppMetadata
bastion_model = Bastionary

class TestUserMetadataModel:
    def test_user_metadata_model(self):
        # create test data
        user_data = {
            "id": 1,
            "app_id": 2,
            "username": "test_user",
            "email": "test_user@example.com",
            "data": {
                "key1": "value1",
                "key2": "value2"
            }
        }

        # create test app metadata
        app_data = {
            "id": 1,
            "name": "test_app",
            "version": 1.0
        }

        # create user metadata
        user_metadata = user_model(
            id=user_data["id"],
            app_id=app_data["id"],
            username=user_data["username"],
            email=user_data["email"],
            data=json.dumps(user_data["data"])
        )

        # test happy path
        with test_app.testclient() as client:
            response = client.post(
                "/api/v1/users/1/metadata",
                headers={"Content-Type": "application/json"},
                data=json.dumps({"key3": "value3", "key4": "value4"})
            )

        assert response.status_code == 200
        assert response.json()["key3"] == "value3"
        assert response.json()["key4"] == "value4"

        # test failure path -- no app metadata found
        with test_app.testclient() as client:
            response = client.get("/api/v1/users/999/metadata")

        assert response.status_code == 404
        assert "User not found" in response.json()["error"]["msg"]

class TestUserMetadataStorage:
    def test_user_metadata_storage(self):
        # create test data
        user_data = {
            "id": 1,
            "app_id": 2,
            "username": "test_user",
            "email": "test_user@example.com",
            "data": {
                "key1": "value1",
                "key2": "value2"
            }
        }

        # create test app metadata
        app_data = {
            "id": 1,
            "name": "test_app",
            "version": 1.0
        }

        # create user metadata
        user_metadata = user_model(
            id=user_data["id"],
            app_id=app_data["id"],
            username=user_data["username"],
            email=user_data["email"],
            data=json.dumps(user_data["data"])
        )

        # test happy path
        with test_app.testclient() as client:
            response = client.get("/api/v1/users/1/metadata")

        assert response.status_code == 200
        assert response.json() == {"key1": "value1", "key2": "value2"}

        # test failure path -- no user metadata found
        with test_app.testclient() as client:
            response = client.get("/api/v1/users/999/metadata")

        assert response.status_code == 404
        assert "User not found" in response.json()["error"]["msg"]
