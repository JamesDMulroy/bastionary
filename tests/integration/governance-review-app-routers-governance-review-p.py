# -*- coding: utf-8; import requests

import pytest
from fastapi import FastAPI

app = FastAPI()

def test_get_governance_review_status_success():
    client = requests.Session()
    response = client.get('http://localhost:8000/api/governance-review/status')
    assert response.status_code == 200

def test_get_governance_review_status_not_found():
    client = requests.Session()
    response = client.get('http://localhost:8000/unknown/path')
    assert response.status_code == 404
