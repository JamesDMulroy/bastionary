import pytest
import requests
from flask import Flask
from app import routers

# test case 1: happy case, status 200
def test_get_reputation_score_status_200():
    app = Flask(__name__)
    app.register_blueprint(routers.reputation_score)
    with app.test_client() as client:
        response = client.get('/api/reputation-score/status')
        assert response.status_code == 200

# test case 2: failure case, status 404
def test_get_reputation_score_status_404():
    app = Flask(__name__)
    with app.test_client() as client:
        response = client.get('/api/reputation-score/status')
        assert response.status_code == 404
