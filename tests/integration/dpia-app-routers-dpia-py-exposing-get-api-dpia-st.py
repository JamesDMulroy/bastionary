from flask import Flask
from app import router

app = Flask(__name__)
app.config['TESTING'] = True

def test_dpia_status_get_success(client):
    response = client.get('/api/dpia/status')
    assert response.status_code == 200
    assert response.json == {'status': 'ok'}

def test_dpia_status_get_not_found(client):
    response = client.get('/api/dpia/notfound')
    assert response.status_code == 404
    assert response.json == {'error': 'not found'}
