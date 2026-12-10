# -*- coding: utf-8 -*-

import ast
import json
import logging
import pytest

from app import metrics

def test_sys_metrics_happy_path():
    # Given that metrics are already set up and running, and that the service
    # is available at `http://localhost:8000/metrics`
    response = metrics.SysMetrics().get_all()
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'
    assert response.json()['data']['cpu']['usage'] == 0.0

def test_sys_metrics_no_server():
    # No server, no metrics
    response = metrics.SysMetrics().get_all()
    assert response.status_code == 500
    assert response.json()['status'] == 'internal_server_error'
    assert response.json()['data']['error'] == 'No server available'
