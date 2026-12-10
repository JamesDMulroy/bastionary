# test_main.py
from app import main, _ALL_API_ROUTERS

def test_success():
    app = main(_ALL_API_ROUTERS)
    response = app.get('/api/my-router/status')
    assert response.status_code == 200
    assert response.json == {'enabled': True, 'version': '0.5.0-sprint'}

def test_failure():
    app = main(_ALL_API_ROUTERS)
    response = app.get('/api/no-such-router/status')
    assert response.status_code == 404
