from flask import Flask
import pytest
import os
from app.routers.bot_classifier import BotClassifierApi

def test_bot_classifier_status_get(happy_path):
    app = Flask(__name__)
    api = BotClassifierApi()
    api.init_app(app)
    api.app_url = 'http://localhost:5000'
    
    with app.test_request_context(path='/api/bot-classifier/status').request.environ as request:
        request.headers['Accept'] = 'application/json'
        resp = api.get('/api/bot-classifier/status')
        assert resp.status_code == 200

def test_bot_classifier_status_get_failure(happy_path):
    app = Flask(__name__)
    api = BotClassifierApi()
    api.init_app(app)
    api.app_url = 'http://localhost:5000'
    
    with app.test_request_context(path='/api/bot-classifier/status').request.environ as request:
        request.headers['Accept'] = 'application/json'
        resp = api.get('/api/bot-classifier/status')
        assert resp.status_code == 404
