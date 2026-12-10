import pytest

from app import create_app
from app.services.analytics import AnalyticsService
from tests.utils import get_test_client

# Define tests
def test_analytics_per_team(app):
    client = get_test_client()
    with client.get('/analytics/per-team'):
        assert client.response.status_code == 200
        assert 'team_count' in client.response.json

def test_analytics_per_user_bad_response(app):
    # Introduce a failure: return a non-existent key
    client = get_test_client()
    client.response.status_code = 500
    with client.get('/analytics/per-team'):
        assert client.response.status_code == 500

def test_analytics_per_user(app):
    client = get_test_client()
    with client.get('/analytics/per-user'):
        assert client.response.status_code == 200
        assert 'user_count' in client.response.json

def test_analytics_per_user_bad_response(app):
    # Introduce a failure: return a non-existent key
    client = get_test_client()
    client.response.status_code = 500
    with client.get('/analytics/per-user'):
        assert client.response.status_code == 500

def test_analytics_per_user_bad_session_id(app):
    client = get_test_client()
    client.session_id = 'invalid_session_id'
    with pytest.raises(KeyError):
        client.get('/analytics/per-user')

def test_analytics_per_team_bad_response_no_session_id(app):
    client = get_test_client()
    client.session_id = 'invalid_session_id'
    with pytest.raises(KeyError):
        client.get('/analytics/per-team')
