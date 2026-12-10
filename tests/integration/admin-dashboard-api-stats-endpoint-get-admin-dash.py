from app.api import routes
from app import app

@pytest.fixture
def app():
    with app.test_request_context():
        yield app

def test_admin_dashboard_happy():
    with app.test_request_context('/admin/dashboard').get('/admin/dashboard'):
        resp = routes.dashboard()
        assert resp.status_code == 200
        assert resp.headers['Content-Type'] == 'application/json'
        assert resp.status == 'OK'

def test_admin_dashboard_failure():
    with app.test_request_context('/admin/dashboard').get('/admin/dashboard'):
        resp = routes.dashboard()
        assert resp.status_code == 403
        assert resp.headers['Content-Type'] == 'application/json'
        assert resp.status == 'Forbidden'
