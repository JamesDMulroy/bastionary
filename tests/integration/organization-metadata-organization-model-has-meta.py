# -*- coding: utf-8
import logging
import json
import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel
from sqlalchemy import Column, Integer

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger()

# Define model
class Organization(BaseModel):
    name: str
    email: str
    metadata_json: str

# Test suite
def test_org():
    app = FastAPI()

    class OrgWithMetadata(BaseModel):
        id_: Integer = 0
        metadata_json: json.JSON

    def test_happy_path():
        # Create a sample data
        data = {"name": "Test Org", "email": "test@example.com"}

        # Create a new Org instance
        org = OrgWithMetadata(id_=1, metadata_json=json.dumps(data))

        # Check that the Org model has the expected metadata
        assert org.metadata_json == json.dumps(data)

    def test_failure_path():
        # Create a sample data with invalid JSON
        data = "Invalid JSON"

        # Create a new Org instance
        org = OrgWithMetadata(id_=1, metadata_json=data)

        # Check that the Org model has the expected metadata
        assert org.metadata_json == data

        # Check that the Org model has an error message
        assert org.json() == "Invalid JSON"
    test_failure_path()
