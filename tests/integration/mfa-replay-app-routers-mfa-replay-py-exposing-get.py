# pytest
import pytest
from flask import Flask, jsonify
from flask_bastion import api

app = Flask(__name__)
api.init_app(app)

def test_happy_path():
    with app.test_request_context(path='/api/mfa-replay/status'):
        response = app.test_client().get('/api/mfa-replay/status')
        assert response.status_code == 200
        assert response.json['status'] == 'active'

def test_fail_path():
    with app.test_request_context(path='/api/mfa-replay/status'):
        response = app.test_client().get('/api/mfa-replay/invalid-status')
        assert response.status_code == 404
        assert response.json == {'error': 'Resource not found'}
