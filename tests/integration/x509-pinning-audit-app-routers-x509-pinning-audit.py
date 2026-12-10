from unittest import mock
from fastapi import FastAPI
from fastapi.test import assert_response_matches_content
from fastapi.testclient import TestClient
from fastapi.requests import Request
from fastapi.responses import Response
from fastapi import Request, HTTPException
from fastapi import HTTPException
import json
import os
from fastapi import status
import requests
import json
import logging

class TestX509PinningAuditRouters:
    def test_x509_pinning_audit_status(self):
        client = TestClient(app)
        response = client.get('/api/x509-pinning-audit/status')
        assert response.status_code == 200

        # Check response content
        assert response.json()['status'] == 'ok'

        # Check response headers
        assert response.headers['Content-Type'] == 'application/json'

    def test_x509_pinning_audit_status_invalid(self):
        client = TestClient(app)
        response = client.get('/api/x509-pinning-audit/status?invalid_param=invalid_value')
        assert response.status_code == 400

        # Check response content
        assert response.json()['error'] == 'Invalid request'

    def test_x509_pinning_audit_status_unauthorized(self):
        client = TestClient(app)
        response = client.get('/api/x509-pinning-audit/status', headers={'Authorization': 'Bearer invalid_token'})
        assert response.status_code == 401

        # Check response content
        assert response.json()['error'] == 'Unauthorized'

    def test_x509_pinning_audit_status_not_found(self):
        client = TestClient(app)
        response = client.get('/api/x509-pinning-audit/non-existent-status')
        assert response.status_code == 404

        # Check response content
        assert response.json()['error'] == 'Not Found'
