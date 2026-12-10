# -*- coding: utf-8 -*-
import pytest
from flask import Flask
from flask import jsonify
from app import app, db, config, api
from app.routers import dns_security
from tests.fixtures import test_client
from tests.utils import api_request_response, assert_status_code, assert_json_content

@pytest.fixture
def client():
    return test_client

def test_security_status(client):
    response = client.get('/api/dns-security/status')
    assert_status_code(response, 200)
    assert_json_content(response, {'status': 'good'})

def test_security_status_no_internet():
    response = client.get('/api/dns-security/status')
    assert_status_code(response, 500)
    assert_json_content(response, {'message': 'no internet'})
