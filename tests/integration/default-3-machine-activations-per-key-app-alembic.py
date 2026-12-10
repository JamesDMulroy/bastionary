#!/usr/bin/env python
# test_add_compliance_and_experiments.py

import pytest
from fastapi import FastAPI
from fastapi.testclient import Client
from fastapi.testconn import FastAPITestConn
from fastapi.encryption import EncryptionManager
from fastapi.config import app

def test_default_compliance():
    app2 = FastAPI()
    c = Client(app2)
    response = c.get('/keys')
    assert response.status_code == 200
    assert response.json['data']['activations'] == 3

def test_default_compliance_no_3():
    app2 = FastAPI(activation_limit=1)
    c = Client(app2)
    response = c.get('/keys')
    assert response.status_code == 200
    assert response.json['data']['activations'] == 1
