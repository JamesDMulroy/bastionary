from flask import Flask

app = Flask(__name__)

def test_governance_session_status():
    with app.test_client().get('/api/governance-session/status'):
        assert response.status_code == 200

def test_governance_session_status_error():
    with app.test_client().get('/api/governance-session/status'):
        assert response.status_code == 500

# test_governance_session_status()
