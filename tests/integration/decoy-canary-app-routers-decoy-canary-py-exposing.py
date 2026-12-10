# coding: utf-8
import json
import responsesetup
from pytest import fixture
from unittest import mock
from flask import Flask, jsonify, request
from tests.testdata import get_test_config
from tests.mock import mock_response
from test_app import app, make_request

app = Flask(__name__)

def test_get_decoy_canary_status_success():
    client = responsesetup.Client()
    responsesetup.activate()

    with mock.patch('app.routers.decoy_canary.get_decoy_canary_status'):
        response = make_request('GET', '/api/decoy-canary/status')

    assert response.status_code == 200
    assert json.loads(response.json) == {'message': 'ok'}

def test_get_decoy_canary_status_fail():
    client = responsesetup.Client()
    responsesetup.activate()

    with mock.patch('app.routers.decoy_canary.get_decoy_canary_status',
                  return_value=Exception('Test error')):
        response = make_request('GET', '/api/decoy-canary/status')

    assert response.status_code == 500
    assert response.json == {'error': 'Internal Server Error'}
