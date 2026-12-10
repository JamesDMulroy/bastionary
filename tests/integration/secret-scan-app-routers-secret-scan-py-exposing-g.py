from flask import Flask, jsonify
app = Flask(__name__)

def test_secret_scan_status(flask_test_client):
    response = flask_test_client.get('/api/secret-scan/status')
    assert response.status_code == 200
    assert response.json['status'] == 'ok'

def test_secret_scan_status_with_error(flask_test_client):
    flask_test_client.get('/api/secret-scan/status', follow_redirects=False)
    assert response.status_code == 500
    assert response.json['error'] == 'Internal Server Error'
