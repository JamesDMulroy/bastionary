# pylint: disable=all

import os
import json
import re

import pytest

# from fastapi import FastAPI, Request

import numpy
import pandas

from fastapi import FastAPI

from fastapi.openapi import OpenAPI
from fastapi.openapi.auto import openapi as api
from fastapi.openapi.auto import schemas, Reference

from fastapi.responses import Response

# from fastapi import Request

import pytest

def test_openapi_auto_generated_success():
    app = FastAPI()
    app.openapi_schema_path = "test_data/openapi.json"
    app.openapi_spec_url = "http://example.com/openapi.json"
    api_openapi_schema = api.openapi_schema(app)
    assert api_openapi_schema is not None
    assert "swagger" in api_openapi_schema
    assert "openapi" in api_openapi_schema
    assert api_openapi_schema["openapi"]["info"] == "Bastion API"
    assert api_openapi_schema["openapi"]["version"] == "1.0"
    assert api_openapi_schema["openapi"]["title"] == "Bastion API"
    assert api_openapi_schema["openapi"]["description"] == "Bastion API"

def test_openapi_auto_generated_failure():
    app = FastAPI()
    app.openapi_spec_url = ""
    with pytest.raises(Exception):
        api.openapi_schema(app)

def test_openapi_auto_generated_invalid_json():
    with pytest.raises(json.JSONDecodeError):
        api.openapi_schema(app)
