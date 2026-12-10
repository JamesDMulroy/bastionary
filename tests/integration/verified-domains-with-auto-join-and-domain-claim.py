import pytest

from typing import Dict
from fastapi import FastAPI
from fastapi.test import client
import dnslib

from domain_verification import DomainVerification

def test_happy_path():
    app = FastAPI()
    app.add_api(DomainVerification)

    client = client(app)
    response = client.get('/verify_domain')

    assert response.status_code == 200

def test_failure_path():
    app = FastAPI()
    app.add_api(DomainVerification)

    client = client(app)
    response = client.get('/verify_domain', headers={'Host': 'nonexistent.com'})

    assert response.status_code == 400
