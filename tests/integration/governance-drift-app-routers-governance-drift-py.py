# -*- coding: utf-8 -*-

import pytest
import responses
import json

def test_get_governance_drift_status_happy_path():
    with responses.RequestsMockServer() as mock:
        responses.add_mock(get='http://example.com/api/governance-drift/status', body='{"status": "success"}')
        resp = app.routers.governance_drift.get_governance_drift_status()
        assert resp.json()['status'] == 'success'

def test_get_governance_drift_status_failure_path():
    with responses.RequestsMockServer() as mock:
        responses.add_mock(get='http://example.com/api/governance-drift/status', body='{"status": "error"}')
        resp = app.routers.governance_drift.get_governance_drift_status()
        assert resp.json()['status'] == 'error'
