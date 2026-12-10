from fastapi import FastAPI
from fastapi import status
from fastapi import FastAPI
import requests
import json
import pytest
from fastapi import FastAPI

app = FastAPI()

def test_happy_path():
    response = requests.get('http://localhost:8000/api/identity-proxy/status')
    assert response.status_code == 200

def test_failure_path():
    response = requests.get('http://localhost:8000/api/identity-proxy/status')
    assert response.status_code != 200
