import requests
import json

class TestOAuthWellKnownDiscovery:
    def test_well_known(self, app, client):
        # Happy path: GET /.well-known/oauth-authorization-server returns expected metadata
        response = client.get('/.well-known/oauth-authorization-server')
        assert response.status_code == 200
        expected_response = {
            'paths': {'authorizationServer': '/.well-known/oauth-authorization-server'},
            'jwks': 'https://example.com/.well-known/jwks.json',
            'scopes': ['openid', 'profile', 'offline_access'],
            'supported_algorithms': ['ES256', 'RS256', 'HS256'],
        }
        assert response.json == expected_response

    def test_jwks_not_found(self, app, client):
        # Failure path: GET /.well-known/oauth-authorization-server returns 404 with jwks not found
        response = client.get('/.well-known/oauth-authorization-server')
        assert response.status_code == 404
        assert 'jwks' not in response.json
