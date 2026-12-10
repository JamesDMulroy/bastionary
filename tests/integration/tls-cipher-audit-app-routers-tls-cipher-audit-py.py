from __future__ import division
from unittest import mock
from app.routers import tls_ciphers_audit
import pytest

@pytest.mark.unit
class TestTLSCTest:
    def test_happy_path(self):
        # Mocking the request context
        with mock.patch('app.routers.tls_ciphers_audit.request_context') as ctx:
            ctx.host = 'localhost'
            ctx.scheme = 'https'
            ctx.port = 8000

            # Create a response object with an expected status code and response body
            from flask import Response
            resp = Response(status=200, headers={'Content-Type': 'application/json'}, 
                            body='{"status": "OK"}')

            # Call the endpoint and assert the result
            from app.routers.tls_ciphers_audit import status_endpoint
            result = status_endpoint()
            assert result.status_code == 200
            assert result.headers['Content-Type'] == 'application/json'
            assert result.json == {'status': 'OK'}

    def test_no_ciphers_specified(self):
        # Mocking the request context
        with mock.patch('app.routers.tls_ciphers_audit.request_context') as ctx:
            ctx.host = 'localhost'
            ctx.scheme = 'http'
            ctx.port = 8000

            # Call the endpoint and assert the result
            from app.routers.tls_ciphers_audit import status_endpoint
            result = status_endpoint()
            assert result.status_code == 400
            assert result.json == {'error': 'No cipher specifed.'}
