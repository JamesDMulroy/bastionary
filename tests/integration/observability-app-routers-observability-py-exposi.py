# test_observability.py
from flask import Response

class TestObservability:
    def test_observability_status_200(self):
        from app import create_app, api_client

        app = create_app()
        api = api_client(app, base_url_for='https://example.com')

        response = api.get('api/observability/status')
        assert response.status_code == 200

    def test_observability_status_500(self):
        from app import create_app, api_client

        app = create_app()
        api = api_client(app, base_url_for='https://example.com')

        response = api.get('api/observability/status')
        assert response.status_code == 500
