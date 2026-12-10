# pytest -m 'broker_audit'

import requests
import json
from typing import Dict
from unittest import TestCase
from fastapi import status
from fastapi.test import client as _client
from src import broker_audit

class TestBrokerAuditStatusEndpoint:
    def test_broker_audit_status_happy_path(self):
        # Set up broker audit status response
        broker_audit_status_response = {'status': 'ok'}
        url = '/api/broker-audit/status'
        response = _client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.json() == broker_audit_status_response

    def test_broker_audit_status_not_found_path(self):
        # Set up broker audit status response
        url = '/api/broker-audit/status'
        response = _client.get(url)
        assert response.status_code == status.HTTP_404_NOT_FOUND
