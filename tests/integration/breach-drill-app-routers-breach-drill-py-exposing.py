import pytest

import numpy as np
from fastapi import FastAPI
from fastapi import status
from fastapi import HTTPException
import requests
from fastapi import responses
from tests import api_test_base
from tests import api_test_utils

app = FastAPI()
api_test_base.init_app(app)
app.add_api_handler(api_test_base.API_Helpers.api_breach_drill_handler, "/api/breach-drill/status")

def test_breach_drill_status_success():
    response = requests.get("http://localhost:8080/api/breach-drill/status")

    assert response.status_code == 200
    assert response.json() == {"status": "running"}

def test_breach_drill_status_fail():
    response = requests.get("http://localhost:8080/api/breach-drill/status?foo=bar")

    assert response.status_code == 500
    assert response.json() == {"error": "Invalid request"}
