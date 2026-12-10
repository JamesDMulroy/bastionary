from flask import Flask, g
from . import app
from tests import get_api, assert_api_response_match

app = Flask('ueba-alert')

def test_get_ueba_alert_status(client):
    api = get_api('/api/ueba-alert/status')
    response = client.get('/api/ueba-alert/status')
    assert_api_response_match(api, response)

def test_get_ueba_alert_status_no_api_url(client):
    api = get_api(None)
    response = client.get('/api/ueba-alert/status')
    assert_api_response_match(api, response, status_code=503)
